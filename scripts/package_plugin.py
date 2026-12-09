#!/usr/bin/env python3
"""Validate and reproducibly archive the credential-free Claude Code plugin."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE_FILES = ('.claude-plugin/plugin.json', '.mcp.json', 'README.md', 'CHANGELOG.md', 'RESEARCH.md')
NAME = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
VERSION = re.compile(r'^\d+\.\d+\.\d+$')
# Hosted catalog from backend mcpConstants.MCP_TOOLS (135 tools); components must not name any other tool.
# Literal on purpose so packaging works without a backend checkout; tests compare it with the checkout when present.
KNOWN_TOOLS = frozenset((
    'ack_worker_inbox', 'cancel_pipeline_run', 'create_pipeline_run', 'estimate_security_run_cost',
    'get_agent_results', 'get_agents', 'get_ai_governance_posture', 'get_asset_detail', 'get_assets',
    'get_compliance_status', 'get_ctem_exposure_receipt', 'get_ctem_exposure_trends',
    'get_ctem_remediation_queue', 'get_data_activity_ledger_status', 'get_data_exposure_summary',
    'get_data_label_coverage', 'get_data_ledger_verification', 'get_data_lineage_trace',
    'get_data_security_journey', 'get_data_security_posture', 'get_data_security_usage',
    'get_delegation_explanation', 'get_endpoint_attestation', 'get_endpoint_detail',
    'get_endpoint_fleet_overview', 'get_endpoint_policy_posture', 'get_endpoint_reach_graph',
    'get_endpoint_remediation_guidance', 'get_enforcement_status', 'get_exercise_cadence',
    'get_exploitability_summary', 'get_findings', 'get_gateway_usage', 'get_governance_control_mappings',
    'get_governance_data_posture', 'get_governance_policy_coverage', 'get_governed_agent_trail',
    'get_identity_lease', 'get_identity_trust_metrics', 'get_insurance_attestation_drift',
    'get_insurance_coverage_gaps', 'get_insurance_evidence_status', 'get_insurance_incident_clock',
    'get_insurance_insurability_score', 'get_insurance_renewal_readiness', 'get_insurance_stay_valid_score',
    'get_insurance_warranty_status', 'get_mcp_capabilities', 'get_mcp_drift_signals', 'get_mcp_monitoring',
    'get_mcp_policy_coverage', 'get_mcp_posture_digest', 'get_mcp_server_detail', 'get_mcp_server_registry',
    'get_mcp_shadow_server_calls', 'get_ot_action', 'get_ot_case', 'get_ot_collector_fleet',
    'get_ot_compliance_evidence', 'get_ot_posture', 'get_ot_segmentation', 'get_pipeline_metrics',
    'get_pipeline_results', 'get_pipeline_status', 'get_pipeline_template', 'get_rasp_overview',
    'get_rasp_threat_response',
    'get_recovery_readiness', 'get_remediation_status', 'get_report', 'get_report_link', 'get_reports',
    'get_residency_posture', 'get_resilience_coverage', 'get_resilience_framework_evidence',
    'get_resilience_overview', 'get_resilience_trend', 'get_services_agreement_status',
    'get_services_authorization_status', 'get_services_billing_status', 'get_services_delivery_status',
    'get_services_guest_inventory', 'get_services_sla_status', 'get_subscription_status',
    'get_vulnerabilities', 'get_vulnerability_detail', 'get_worker', 'invoke_worker',
    'link_vulnerability_ticket', 'list_classified_traffic', 'list_corrective_actions',
    'list_critical_services', 'list_ctem_campaigns', 'list_delegation_allowlist', 'list_endpoint_findings',
    'list_endpoint_software', 'list_exercise_outcomes', 'list_exposures', 'list_gateway_events',
    'list_governed_agents', 'list_identity_agents', 'list_identity_leases', 'list_insurance_material_changes',
    'list_insurance_obligations', 'list_insurance_policies', 'list_ot_assets', 'list_ot_detections',
    'list_ot_exposures', 'list_pipeline_ingest_formats', 'list_pipeline_runs', 'list_pipeline_templates',
    'list_prioritized_vulnerabilities', 'list_rasp_alerts', 'list_rasp_events', 'list_rasp_policies',
    'list_resilience_evidence', 'list_security_personas', 'list_services_engagements', 'list_workers',
    'lookup_context', 'propose_rasp_policy', 'provision_channel_thread', 'quarantine_mcp_server', 'read_worker_inbox',
    'request_ctem_remediation', 'revoke_agent_delegation', 'revoke_identity_lease', 'run_security_scan',
    'simulate_mcp_policy', 'simulate_rasp_ai_policy', 'transition_vulnerability_state',
    'update_rasp_alert_status', 'get_post_quantum_cbom', 'get_post_quantum_summary', 'list_post_quantum_risks'
))
TOOL_REFERENCE = re.compile(r'`([a-z]+(?:_[a-z]+)+)`')
# Backticked snake_case words are also used for argument and enum values (iec_62443, owasp_agentic, not_run).
# Only words that start with a verb used by a catalog tool name are treated as tool references.
TOOL_VERBS = frozenset(name.split('_')[0] for name in KNOWN_TOOLS)
# Tools that write CLOY records, start billable runs or mint share links: backend annotations are not read-only.
# A skill may not pre-approve them (allowed-tools) and every agent must withhold the WITHHELD_FROM_AGENTS subset.
MUTATING_TOOLS = frozenset((
    'cancel_pipeline_run', 'create_pipeline_run', 'get_report_link', 'link_vulnerability_ticket',
    'propose_rasp_policy', 'quarantine_mcp_server', 'request_ctem_remediation', 'revoke_agent_delegation',
    'revoke_identity_lease', 'run_security_scan', 'transition_vulnerability_state', 'update_rasp_alert_status',
    'invoke_worker', 'ack_worker_inbox', 'provision_channel_thread'))
# run_security_scan and cancel_pipeline_run stay available to agents (approved, idempotent run workflow).
WITHHELD_FROM_AGENTS = MUTATING_TOOLS - {'run_security_scan', 'cancel_pipeline_run', 'get_report_link'}
PLUGIN_TOOL_PREFIX = 'mcp__plugin_cloy-security_cloy-security-api__'
LIST_FIELD = re.compile(r'^(allowed-tools|disallowedTools|tools|disallowed-tools):[ \t]*$')
LIST_ITEM = re.compile(r'^\s+-\s+(\S+)\s*$')
SKILL_DESCRIPTION_LIMIT = 1536  # Claude Code truncates description + when_to_use in the skill listing
PLUGIN_NAME = 'cloy-security'


def frontmatterTools(text: str) -> dict[str, list[str]]:
    """Tool lists declared as YAML block lists in the frontmatter (stdlib only; inline lists are rejected)."""
    head = text.split('\n---\n', 1)[0]
    fields: dict[str, list[str]] = {}
    current = None
    for line in head.splitlines()[1:]:
        match = LIST_FIELD.match(line)
        if match:
            current = fields.setdefault(match.group(1), [])
        elif current is not None and LIST_ITEM.match(line):
            current.append(LIST_ITEM.match(line).group(1))
        else:
            current = None
            if re.match(r'^(allowed-tools|disallowedTools|tools|disallowed-tools):\s*\S', line):
                raise ValueError('Tool lists must be YAML block lists: ' + line.split(':')[0])
    return fields


def checkToolLists(path: Path, text: str) -> None:
    for field, entries in frontmatterTools(text).items():
        for entry in entries:
            if not entry.startswith(PLUGIN_TOOL_PREFIX):
                raise ValueError(f'{path.name}: {field} entry is not a plugin MCP tool: {entry}')
            tool = entry[len(PLUGIN_TOOL_PREFIX):]
            if tool not in KNOWN_TOOLS:
                raise ValueError(f'{path.name}: {field} names unknown MCP tool: {tool}')
            if field in ('allowed-tools', 'tools') and tool in MUTATING_TOOLS:
                raise ValueError(f'{path.name}: {field} pre-approves mutating tool: {tool}')
    if path.parent.name == 'agents':
        withheld = {entry[len(PLUGIN_TOOL_PREFIX):] for entry in frontmatterTools(text).get('disallowedTools', [])}
        if withheld != WITHHELD_FROM_AGENTS:
            raise ValueError(f'{path.name}: disallowedTools must withhold exactly the mutating record-changing tools')
# Anthropic directory listing fields; Claude Code ignores them at load time.
LISTING_URLS = ('homepage', 'supportUrl', 'privacyPolicyUrl', 'termsOfServiceUrl', 'documentationUrl', 'repository')
ICON_SUFFIXES = ('.png', '.svg', '.jpg', '.jpeg', '.webp')


def iconFiles(root: Path) -> list[Path]:
    icon = json.loads((root / '.claude-plugin/plugin.json').read_text()).get('icon')
    if icon is None:
        return []
    if (not isinstance(icon, str) or not icon.startswith('./') or '..' in Path(icon).parts
            or Path(icon).suffix.lower() not in ICON_SUFFIXES):
        raise ValueError('Plugin icon must be a ./ image path inside the plugin')
    return [root / icon[2:]]


def packageFiles(root: Path) -> list[Path]:
    files = [root / name for name in BASE_FILES] + iconFiles(root)
    files += sorted((root / 'agents').glob('*.md'))
    files += sorted((root / 'commands').glob('*.md'))
    files += sorted((root / 'skills').glob('*/SKILL.md'))
    for path in files:
        relative = path.relative_to(root)
        if not path.is_file() or any((root / Path(*relative.parts[:index])).is_symlink() for index in range(1, len(relative.parts) + 1)):
            raise ValueError('Missing or unsafe package member: ' + str(relative))
        if len(relative.parts) > 1 and relative.parts[0] in ('agents', 'commands', 'skills'):
            name = relative.parts[1] if relative.parts[0] == 'skills' else path.stem
            if not NAME.fullmatch(name):
                raise ValueError('Invalid component name')
    if not all(any(path.relative_to(root).parts[0] == component for path in files) for component in ('agents', 'commands', 'skills')):
        raise ValueError('Missing plugin component')
    return sorted(files, key=lambda path: str(path.relative_to(root)))


def validate(root: Path = ROOT) -> list[Path]:
    files = packageFiles(root)
    manifest = json.loads((root / '.claude-plugin/plugin.json').read_text())
    if not NAME.fullmatch(manifest.get('name', '')) or not VERSION.fullmatch(manifest.get('version', '')):
        raise ValueError('Invalid plugin identity/version')
    if not manifest.get('description') or not manifest.get('author', {}).get('name'):
        raise ValueError('Missing plugin metadata')
    for field in LISTING_URLS:
        value = manifest.get(field)
        if value is not None and (not isinstance(value, str) or urlsplit(value).scheme != 'https' or not urlsplit(value).hostname):
            raise ValueError(f'Manifest {field} must be an HTTPS URL')
    if any(key in manifest for key in ('hooks', 'settings', 'agents', 'skills', 'commands', 'mcpServers')):
        raise ValueError('Use native default component locations only')
    checkVersionConsistency(root, manifest)
    servers = json.loads((root / '.mcp.json').read_text())
    expected = {'mcpServers': {'cloy-security-api': {'type': 'http', 'url': '${CLOY_MCP_URL:-https://mcp.clovinsec.com/api/v1/mcp}'}}}
    if servers != expected:
        raise ValueError('Unexpected transport, endpoint or credential-bearing configuration')
    if (root / 'settings.json').exists() or (root / 'hooks/hooks.json').exists() or list((root / 'agents').glob('*/agent.md')):
        raise ValueError('Obsolete runtime component remains')
    for path in files:
        if path.suffix != '.md' or path.name in ('README.md', 'CHANGELOG.md', 'RESEARCH.md'):
            continue
        text = path.read_text()
        if not text.startswith('---\n') or '\n---\n' not in text[4:]:
            raise ValueError('Missing component frontmatter')
        if any(fragment in text for fragment in ('curl ', '@latest', '/tmp/', 'CLOY_AUTH_TOKEN', 'CLOY_API_KEY')):
            raise ValueError('Obsolete shell/credential workflow')
        unknown = {name for name in TOOL_REFERENCE.findall(text) if name.split('_')[0] in TOOL_VERBS} - KNOWN_TOOLS
        if unknown:
            raise ValueError('Unknown MCP tool reference: ' + ', '.join(sorted(unknown)))
        checkToolLists(path, text)
        if path.name == 'SKILL.md' and len(re.search(r'^description:\s*(.*)$', text, re.M).group(1)) > SKILL_DESCRIPTION_LIMIT:
            raise ValueError(f'{path.parent.name}: description exceeds the skill listing limit')
    return files


def checkVersionConsistency(root: Path, manifest: dict) -> None:
    """CHANGELOG top entry and the repository marketplace entry must agree with plugin.json."""
    changelog = re.search(r'^## \[?(\d+\.\d+\.\d+)\]?', (root / 'CHANGELOG.md').read_text(), re.M)
    if not changelog or changelog.group(1) != manifest['version']:
        raise ValueError('CHANGELOG.md top entry must match the manifest version')
    marketplace = root.parents[2] / '.claude-plugin/marketplace.json'
    if marketplace.is_file():
        entries = [entry for entry in json.loads(marketplace.read_text()).get('plugins', []) if entry.get('name') == manifest['name']]
        if len(entries) != 1 or entries[0].get('description') != manifest.get('description') or 'version' in entries[0]:
            raise ValueError('Marketplace entry must match the manifest name and description and must not pin its own version')


def build(root: Path = ROOT, destination: Path | None = None) -> Path:
    files = validate(root)
    manifest = json.loads((root / '.claude-plugin/plugin.json').read_text())
    destination = destination or root / 'dist'
    destination.mkdir(parents=True, exist_ok=True)
    output = destination / f"{manifest['name']}-claude-code-{manifest['version']}.zip"
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            info = zipfile.ZipInfo(str(path.relative_to(root)), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compresslevel=9)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix('.zip.sha256').write_text(f'{digest}  {output.name}\n')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('validate', 'build'))
    args = parser.parse_args()
    if args.action == 'validate':
        print(f'Validated {len(validate())} allowlisted package files')
    else:
        print(build())


if __name__ == '__main__':
    main()
