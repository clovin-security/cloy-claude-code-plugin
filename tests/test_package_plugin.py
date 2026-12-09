"""Archive safety and native component discovery regressions."""
import ast
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

SPEC = importlib.util.spec_from_file_location('package_plugin', Path(__file__).resolve().parents[1] / 'scripts/package_plugin.py')
package = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(package)


def backendCatalogPath():
    backend = Path(os.environ.get('CLOY_BACKEND_DIR') or package.ROOT.parents[4] / 'backend')
    path = backend / 'api/services/integrations/mcp/catalog/mcpConstants.py'
    return path if path.is_file() else None


def backendMutatingTools():
    """Tools whose backend annotations are not read-only (mirrors the annotation loop in mcpConstants); None without a checkout."""
    path = backendCatalogPath()
    if path is None:
        return None
    tree = ast.parse(path.read_text())
    overrides = {}
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and getattr(node.target, 'id', '') == 'MCP_TOOL_ANNOTATIONS':
            overrides = ast.literal_eval(node.value)
    mutating = set()
    for name in backendToolNames():
        readOnly = overrides[name]['readOnlyHint'] if name in overrides else (
            name.startswith(('get_', 'list_')) or name == 'estimate_security_run_cost')
        if not readOnly:
            mutating.add(name)
    return mutating


def backendToolNames():
    """Tool names in backend MCP_TOOLS, parsed without importing the backend; None when no checkout exists."""
    path = backendCatalogPath()
    if path is None:
        return None
    names = set()
    for node in ast.parse(path.read_text()).body:
        value = None
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(target, ast.Name) and target.id == 'MCP_TOOLS' for target in targets):
                value = node.value
        elif (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
              and isinstance(node.value.func, ast.Attribute) and node.value.func.attr == 'extend'
              and isinstance(node.value.func.value, ast.Name) and node.value.func.value.id == 'MCP_TOOLS'):
            value = node.value.args[0]
        if value is not None:
            names.update(tool['name'] for tool in ast.literal_eval(value))
    return names


CONTRACT_PROGRAM = (
    "import json, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import jsonschema\n"
    "from api.services.integrations.mcp.catalog import mcpConstants as c\n"
    "from api.services.integrations.mcp.catalog.mcpOutputSchemas import allOutputSchemas\n"
    "from api.services.integrations.mcp.server import mcpServerService as server\n"
    "from integrations.security.mcpTokenManager import VALID_SCOPES\n"
    "schemas, problems = allOutputSchemas(), []\n"
    "for t in c.MCP_TOOLS:\n"
    "    n, schema = t['name'], schemas.get(t['name'])\n"
    "    if not isinstance(schema, dict):\n"
    "        problems.append(n + ': no outputSchema')\n"
    "    else:\n"
    "        try:\n"
    "            jsonschema.Draft202012Validator.check_schema(schema)\n"
    "        except jsonschema.SchemaError as e:\n"
    "            problems.append(n + ': outputSchema invalid: ' + e.message)\n"
    "        if server._toolDescriptor(t).get('outputSchema') != schema:\n"
    "            problems.append(n + ': tools/list does not advertise the outputSchema')\n"
    "    hints = t.get('annotations') or {}\n"
    "    problems += [n + ': ' + h + ' not an explicit boolean' for h in\n"
    "                 ('readOnlyHint', 'destructiveHint', 'idempotentHint', 'openWorldHint') if not isinstance(hints.get(h), bool)]\n"
    "    if not str(t.get('title') or '').strip():\n"
    "        problems.append(n + ': title missing')\n"
    "    scopes = list(t.get('requiredScopes') or [t['requiredScope']])\n"
    "    problems += [n + ': invalid scope ' + s for s in scopes + [t['requiredScope']] if s not in VALID_SCOPES]\n"
    "print('CONTRACT_JSON:' + json.dumps({'count': len(c.MCP_TOOLS), 'problems': problems}))\n")


def backendContract():
    """(tool count, problems) from importing the backend catalog in a child process; None without a checkout."""
    path = backendCatalogPath()
    if path is None:
        return None
    backend = path.parents[5]
    done = subprocess.run([sys.executable, '-c', CONTRACT_PROGRAM, str(backend)], cwd=backend, capture_output=True,
                          text=True, timeout=180, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
    lines = [line for line in done.stdout.splitlines() if line.startswith('CONTRACT_JSON:')]
    if done.returncode != 0 or not lines:
        raise AssertionError('backend present but its catalog could not be imported: ' + done.stderr[-500:])
    result = json.loads(lines[-1][len('CONTRACT_JSON:'):])
    return result['count'], result['problems']


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / 'plugin'
        shutil.copytree(package.ROOT, self.root, ignore=shutil.ignore_patterns('dist', '__pycache__'))

    def tearDown(self):
        self.temp.cleanup()

    def test_archive_is_reproducible_and_excludes_unrelated_files(self):
        (self.root / '.env').write_text('secret=must-not-ship')
        (self.root / 'scripts/credentials.txt').write_text('secret=must-not-ship')
        first = package.build(self.root).read_bytes()
        second = package.build(self.root).read_bytes()
        self.assertEqual(first, second)
        output = package.build(self.root)
        self.assertEqual(output.with_suffix('.zip.sha256').read_text().split()[0], hashlib.sha256(first).hexdigest())
        with zipfile.ZipFile(output) as archive:
            self.assertIn('.claude-plugin/plugin.json', archive.namelist())
            self.assertIn('.mcp.json', archive.namelist())
            self.assertNotIn('.env', archive.namelist())
            self.assertFalse(any(name.startswith(('scripts/', 'tests/', 'hooks/')) for name in archive.namelist()))
            self.assertNotIn(b'must-not-ship', b''.join(archive.read(name) for name in archive.namelist()))

    def test_flat_default_components_are_complete(self):
        files = package.validate(self.root)
        self.assertEqual(len(list((self.root / 'agents').glob('*.md'))), 8)
        skills = {path.parent.name for path in (self.root / 'skills').glob('*/SKILL.md')}
        self.assertGreaterEqual(skills, {'security-scan', 'findings', 'insurance-posture', 'ot-posture',
                                         'endpoint-posture', 'ai-governance', 'mcp-control-plane', 'services-delivery'})
        manifest = json.loads((self.root / '.claude-plugin/plugin.json').read_text())
        self.assertNotIn('agents', manifest)
        self.assertNotIn('hooks', manifest)
        self.assertTrue(files)

    def test_symlink_file_cannot_enter_archive(self):
        target = self.root / 'agents/pentester.md'
        target.unlink()
        outside = Path(self.temp.name) / 'private.md'
        outside.write_text('private')
        target.symlink_to(outside)
        with self.assertRaises(ValueError):
            package.build(self.root)

    def test_symlink_component_directory_cannot_enter_archive(self):
        outside = Path(self.temp.name) / 'agents'
        shutil.move(self.root / 'agents', outside)
        (self.root / 'agents').symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            package.build(self.root)

    def test_shell_or_credentials_transport_rejected(self):
        path = self.root / '.mcp.json'
        path.write_text(json.dumps({'mcpServers': {'cloy-security-api': {'command': 'npx', 'args': ['unverified@latest']}}}))
        with self.assertRaises(ValueError):
            package.build(self.root)

    def test_obsolete_automatic_hooks_rejected(self):
        (self.root / 'hooks').mkdir(exist_ok=True)
        (self.root / 'hooks/hooks.json').write_text('{}')
        with self.assertRaises(ValueError):
            package.build(self.root)

    def test_unknown_mcp_tool_reference_rejected(self):
        path = self.root / 'skills/security-operations/SKILL.md'
        path.write_text(path.read_text() + '\nUse `get_pipeline_templates` for CI/CD.\n')
        with self.assertRaisesRegex(ValueError, 'get_pipeline_templates'):
            package.validate(self.root)

    def test_skill_names_and_descriptions_parse_as_yaml(self):
        import yaml
        for path in (self.root / 'skills').glob('*/SKILL.md'):
            metadata = yaml.safe_load(path.read_text().split('---', 2)[1])
            self.assertEqual(metadata['name'], path.parent.name)
            self.assertIsInstance(metadata['description'], str)
            self.assertTrue(metadata['description'])

    def test_uncertain_handoff_blocks_another_assessment(self):
        scan = (self.root / 'skills/security-scan/SKILL.md').read_text()
        operations = (self.root / 'skills/security-operations/SKILL.md').read_text()
        status = (self.root / 'commands/status.md').read_text()
        for text in (scan, operations, status):
            self.assertIn('reconciliationRequired', text)
            self.assertIn('another assessment', text)
        self.assertIn('executionReadiness', operations)
        self.assertIn('not_observed', operations)
        self.assertIn('do not start another assessment', scan)
        for text in (scan, status):
            self.assertIn('runtime.error', text)
        self.assertIn('do not attribute that count to the requested run', status)
        for text in (scan, operations):
            self.assertIn('dispatchState reconciled', text)
        self.assertIn('do not offer to settle it yourself', scan)

    def test_directory_icon_ships_and_listing_urls_are_https(self):
        with zipfile.ZipFile(package.build(self.root)) as archive:
            self.assertEqual(archive.read('assets/icon.png'), (self.root / 'assets/icon.png').read_bytes())
        path = self.root / '.claude-plugin/plugin.json'
        original = path.read_text()
        for change in ({'icon': '../outside.png'}, {'icon': 'assets/icon.png'}, {'icon': './assets/missing.png'},
                       {'icon': './README.md'}, {'privacyPolicyUrl': 'http://clovinsec.com/privacy-policy'},
                       {'supportUrl': 'https:'}):
            with self.subTest(change=change):
                path.write_text(json.dumps({**json.loads(original), **change}))
                with self.assertRaises(ValueError):
                    package.validate(self.root)

    def test_known_tools_match_backend_catalog(self):
        names = backendToolNames()
        if names is None:
            self.skipTest('backend checkout not present; set CLOY_BACKEND_DIR to compare')
        self.assertEqual(package.KNOWN_TOOLS, names)
        self.assertEqual(len(package.KNOWN_TOOLS), 135)  # 130 + lookup_context (2026-11-25) + get_rasp_threat_response (DB-B-075)

    def test_backend_output_schemas_annotations_titles_and_scopes_are_valid(self):
        result = backendContract()
        if result is None:
            self.skipTest('backend not importable; set CLOY_BACKEND_DIR to verify')
        count, problems = result
        self.assertEqual(count, len(package.KNOWN_TOOLS))
        self.assertEqual(problems, [])

    def test_mutating_tools_match_backend_annotations(self):
        names = backendMutatingTools()
        if names is None:
            self.skipTest('backend checkout not present; set CLOY_BACKEND_DIR to compare')
        self.assertEqual(package.MUTATING_TOOLS, names)
        self.assertLessEqual(package.WITHHELD_FROM_AGENTS, package.MUTATING_TOOLS)

    def test_posture_skills_only_preapprove_read_tools(self):
        for name in ('insurance-posture', 'ot-posture', 'endpoint-posture', 'ai-governance', 'mcp-control-plane',
                     'services-delivery', 'cyber-resilience', 'context-lookup'):
            tools = package.frontmatterTools((self.root / 'skills' / name / 'SKILL.md').read_text())['allowed-tools']
            self.assertTrue(tools, name)
            short = {entry[len(package.PLUGIN_TOOL_PREFIX):] for entry in tools}
            self.assertLessEqual(short, package.KNOWN_TOOLS - package.MUTATING_TOOLS, name)

    def test_specialized_module_tools_are_all_covered_by_a_skill(self):
        if backendCatalogPath() is None:
            self.skipTest('backend checkout not present; set CLOY_BACKEND_DIR to compare')
        family = re.compile(r'insurance|_ot_|endpoint|governance|governed|services|resilience|recovery|exercise|corrective')
        controlPlane = {'get_mcp_posture_digest', 'get_mcp_server_detail', 'get_mcp_drift_signals',
                        'get_mcp_policy_coverage', 'get_mcp_shadow_server_calls'}
        module = {name for name in backendToolNames() if family.search(name)} | controlPlane
        self.assertEqual(len(module), 56)  # 46 + the 10 Cyber Resilience reads (list_critical_services already matched 'services')
        covered = set()
        for path in (self.root / 'skills').glob('*/SKILL.md'):
            covered |= {entry[len(package.PLUGIN_TOOL_PREFIX):] for entry in
                        package.frontmatterTools(path.read_text()).get('allowed-tools', [])}
        self.assertEqual(sorted(module - covered), [])

    def test_agents_withhold_record_changing_tools(self):
        for path in (self.root / 'agents').glob('*.md'):
            withheld = {entry[len(package.PLUGIN_TOOL_PREFIX):] for entry in
                        package.frontmatterTools(path.read_text())['disallowedTools']}
            self.assertEqual(withheld, package.WITHHELD_FROM_AGENTS, path.name)

    def test_preapproving_a_mutating_tool_is_rejected(self):
        path = self.root / 'skills/ot-posture/SKILL.md'
        text = path.read_text().replace('allowed-tools:\n', 'allowed-tools:\n  - ' + package.PLUGIN_TOOL_PREFIX + 'quarantine_mcp_server\n', 1)
        path.write_text(text)
        with self.assertRaisesRegex(ValueError, 'quarantine_mcp_server'):
            package.validate(self.root)

    def test_unknown_tool_in_allowed_tools_and_inline_lists_are_rejected(self):
        path = self.root / 'skills/ot-posture/SKILL.md'
        original = path.read_text()
        path.write_text(original.replace('allowed-tools:\n', 'allowed-tools:\n  - ' + package.PLUGIN_TOOL_PREFIX + 'get_ot_everything\n', 1))
        with self.assertRaisesRegex(ValueError, 'get_ot_everything'):
            package.validate(self.root)
        path.write_text(original.replace('allowed-tools:\n', 'allowed-tools: Read\n#', 1))
        with self.assertRaises(ValueError):
            package.validate(self.root)

    def test_agent_that_stops_withholding_is_rejected(self):
        path = self.root / 'agents/pentester.md'
        path.write_text(path.read_text().replace('  - ' + package.PLUGIN_TOOL_PREFIX + 'revoke_identity_lease\n', ''))
        with self.assertRaisesRegex(ValueError, 'disallowedTools'):
            package.validate(self.root)

    def test_changelog_and_marketplace_track_the_manifest(self):
        manifest = json.loads((self.root / '.claude-plugin/plugin.json').read_text())
        self.assertTrue((self.root / 'CHANGELOG.md').read_text().startswith('# Changelog\n\n## ' + manifest['version']))
        path = self.root / '.claude-plugin/plugin.json'
        path.write_text(json.dumps({**manifest, 'version': '9.9.9'}))
        with self.assertRaisesRegex(ValueError, 'CHANGELOG'):
            package.validate(self.root)

    def test_skill_descriptions_fit_the_listing_budget(self):
        import yaml
        for path in (self.root / 'skills').glob('*/SKILL.md'):
            metadata = yaml.safe_load(path.read_text().split('---', 2)[1])
            self.assertLessEqual(len(metadata['description']), package.SKILL_DESCRIPTION_LIMIT, path.parent.name)

    def test_insurance_and_ot_skills_keep_their_safety_language(self):
        insurance = (self.root / 'skills/insurance-posture/SKILL.md').read_text()
        for phrase in ('counsel', 'primary_read', 'multi_source', 'Nothing in this workflow sends a notice',
                       'never as 0 or 100', 'it never scans'):
            self.assertIn(phrase, insurance)
        ot = (self.root / 'skills/ot-posture/SKILL.md').read_text()
        for phrase in ('certificationClaim', 'send nothing to controllers', 'Untrusted'):
            self.assertIn(phrase, ot)

    def test_services_delivery_skill_is_read_only_and_states_its_limits(self):
        text = (self.root / 'skills/services-delivery/SKILL.md').read_text()
        tools = {entry[len(package.PLUGIN_TOOL_PREFIX):] for entry in
                 package.frontmatterTools(text)['allowed-tools']}
        self.assertEqual(tools, {'list_services_engagements', 'get_services_sla_status',
                                 'get_services_authorization_status', 'get_services_agreement_status',
                                 'get_services_billing_status', 'get_services_delivery_status',
                                 'get_services_guest_inventory'})
        self.assertFalse(tools & package.MUTATING_TOOLS)
        for phrase in ('counts and states only', 'tenant-scoped', 'engagements:pay', 'not an engagement outcome',
                       'strictly read-only'):
            self.assertIn(phrase, text)

    def test_frontmatter_is_valid_for_agents_and_commands(self):
        import yaml
        for component in ('agents', 'commands'):
            for path in (self.root / component).glob('*.md'):
                metadata = yaml.safe_load(path.read_text().split('---', 2)[1])
                self.assertIsInstance(metadata['description'], str)
                if component == 'agents':
                    self.assertEqual(metadata['name'], path.stem)


if __name__ == '__main__':
    unittest.main()
