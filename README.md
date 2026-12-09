# CLOY security for Claude Code

**Install from this repository:** `/plugin marketplace add clovin-security/cloy-claude-code-plugin`, then `/plugin install cloy-security@cloy-security`. The plugin connects to the hosted CLOY MCP server (`https://mcp.clovinsec.com/api/v1/mcp`) and needs a CLOY account; read scopes are the default. MIT licensed.

This native Claude Code plugin uses the hosted CLOY HTTP MCP endpoint. Its fourteen skills and eight local agents guide approved security assessments, findings, compliance, cloud security, threat modeling, operations and read-only module posture (cyber insurance, OT, endpoint, AI governance, MCP control plane, Clovin Services delivery). Runnable personas, templates and tools come from the authenticated backend catalog, rather than a promised fixed persona count.

## Load and authenticate

Use Claude Code v2.1.281 or later for manifest MCP validation; this package was validated with v2.1.284 and v2.1.318 (strict). The `cloy-plugins` repository root ships `.claude-plugin/marketplace.json`: add it with `/plugin marketplace add <repo-root-or-github-repo>` and run `/plugin install cloy-security@cloy-plugins`. For development, load the source directory directly with `claude --plugin-dir /absolute/path/to/claude-code`. In Claude Code run `/mcp`, select the plugin-provided `cloy-security-api` server, and complete its browser OAuth flow. Then use `/cloy-security:status` for an authenticated read and `/cloy-security:help` for workflows.

The default URL is `https://mcp.clovinsec.com/api/v1/mcp`. This is a connection configuration, not a claim that the endpoint is currently deployed or ready. For self-hosting, set `CLOY_MCP_URL` to the operator-provided exact HTTPS `/api/v1/mcp` URL before starting Claude Code. Do not point it at the legacy `/message` or outbound server-management endpoints.

The operator must configure resource metadata, a trusted issuer, issuer client identification/registration and exact localhost callback policy. Claude Code supports dynamically registered or automatically discovered clients and preconfigured OAuth client IDs. If pre-registration is required, follow the [official native MCP setup](https://code.claude.com/docs/en/mcp) using the real client ID and callback port; never ship secrets or guessed IDs in this package. The CLOY backend deployment guide is `backend/integrations/MCP-CAPABILITIES.md` (Part II — hosted MCP resource and issuer setup) in the CLOY source checkout. Its resource introspection credentials belong on the backend host, not the Claude client.

## Workflows

| Skill | Behavior |
|---|---|
| `/cloy-security:security-scan` | Discover persona/approved asset; start one idempotent authorized run; inspect its actual state. |
| `/cloy-security:findings` | Retrieve bounded finding summaries for an exact run and report summaries. |
| `/cloy-security:cloud-security` | Select a supported cloud persona and approved asset. |
| `/cloy-security:compliance-audit` | Read posture or request an authorized assessment. |
| `/cloy-security:threat-model` | Ground assumptions and attack paths in available asset/evidence data. |
| `/cloy-security:security-operations` | Read capabilities, history, monitoring, billing, estimates, and available templates/metrics. |
| `/cloy-security:insurance-posture` | Read-only cyber-insurance view: incident notice clocks from the awareness time (advisory, verify with counsel), policies, coverage gaps, evidence, obligations, renewal readiness, attestation drift, stay-valid and insurability scores, warranty status, material changes. |
| `/cloy-security:ot-posture` | Read-only OT view: source and collector health, assets, detections, IEC 62443 / NIS2 / NERC CIP evidence links, declared segmentation, exposure reviews, cases and action records. Nothing is sent to controllers. |
| `/cloy-security:endpoint-posture` | Read-only endpoint view: fleet risk, device detail, findings, AI-tool policy posture, software, reach graph, remediation guidance, attestation. No response actions exist. |
| `/cloy-security:ai-governance` | Read-only AI/agent governance view: governed agents and evidenced tiers, data posture, policy coverage gaps, ISO/IEC 42001 and OWASP Agentic mappings (coverage evidence, not certification). |
| `/cloy-security:mcp-control-plane` | Read-only MCP server posture: digest, server detail, drift and poisoning signals, policy coverage, shadow-server calls. No MCP server is contacted. |
| `/cloy-security:services-delivery` | Read-only Clovin Cyber Services view for your own engagements: pipeline and overdue state, SLA clocks and retainer hour bank, authorization-to-test, agreement and e-sign state, invoice status counts and aging, milestone and deliverable counts, guest-access hygiene. Counts and states only, no amounts, never an engagement outcome; the billing read needs `engagements:pay` on the credential owner. |

Claude Code exposes the hosted tools as `mcp__plugin_cloy-security_cloy-security-api__<tool>`; use that full name in permission rules or `allowed-tools`. Run IDs come from the backend. Local agent names guide workflow selection; discover actual persona identifiers before executing. Approval, tenant membership, entitlements, billing and target boundaries remain enforced by CLOY. Execution acceptance is not successful completion. Status and results are explicit reads; closing Claude Code does not cancel durable backend work.

The eight read-only skills (the posture skills plus `context-lookup`) pre-approve (`allowed-tools`) only the read tools they name, for the turn in which they run; `claude plugin validate` does not restrict anything else, so Claude Code's normal permission prompts still govern every other tool. The eight agents withhold (`disallowedTools`) the twelve tools that change CLOY records or start billable pipeline runs; run those from the main session with explicit approval. The hosted server exposes 120 tools. Claude Code defers MCP tools by default (tool search), so only names and the server instructions load at session start. The server itself marks just `get_mcp_capabilities` and `list_security_personas` with `anthropic/alwaysLoad` (so discovery works without a search; Claude Code v2.1.285 or later honours the per-tool hint) and sets `anthropic/maxResultSizeChars` (65,536 characters, above Claude Code's 50,000-character default) on list and large-result reads; the plugin sets no `alwaysLoad` of its own. Tools carry accurate hints: reads are `readOnlyHint` true, and `run_security_scan` and `create_pipeline_run` are `idempotentHint` true because they require an `idempotencyKey`, so a retry with the same key has no further effect (never reuse a new key). The server speaks MCP 2026-07-28 stateless mode (`resultType`, `ttlMs`, `cacheScope`) as well as 2025-11-25, 2025-06-18 and 2025-03-26; Claude Code negotiates the version and the plugin needs no change.

MCP returns account data to Claude Code when invoked. Use the least scope needed. The server advertises only the read-only baseline (`*:read`) as `scopes_supported`; write and execute scopes are not requested up front and are obtained by `insufficient_scope` step-up when a tool needs them. Module scopes are `insurance:read`, `endpoint:read` and `gateway:read` (AI governance and MCP control plane), with OT using `agents:read` and the Services delivery reads using `compliance:read`; each also needs the matching module entitlement and live workspace permission (`engagements:view`, plus `engagements:pay` for the services billing read), and fails closed without them. If a call returns `insufficient_scope`, approve the challenged scope or have an administrator grant it, then re-authenticate with `/mcp`. Monitoring/cost data requires additional billing read access. Account revocation and unlinking use the issuer and native MCP controls. The package ships no session hooks, raw transcript uploader, shell scanning runtime, forced main agent or API credentials.

## Runs awaiting billing reconciliation

If a start's credit debit or queue hand-off outcome is unknown, the backend flags the run and the skills stop new assessments for the workspace. Only a CLOY billing operator can settle it, from the admin console against the run-tagged ledger record (refund, keep charge, no charge or manual). Monitoring then shows dispatchState `reconciled` and assessments can resume. No plugin tool can refund credits or clear the flag; give support the run ID instead.

## Validate and package

From this directory run:

- `claude plugin validate . --strict`
- `python3 scripts/package_plugin.py validate`
- `python3 -m unittest discover -s tests -v`
- `python3 scripts/package_plugin.py build`

The reproducible ZIP and SHA-256 checksum appear in `dist/`. Only manifests, flat agent/command Markdown, skill entrypoints and the package documentation are included (the icon under `assets/` ships too). Build/test scripts, local environment files, credentials and unrelated repository contents are excluded. Extract the ZIP to its own directory and validate/load that directory; a ZIP alone is not a marketplace installation command.

The repository marketplace entry `cloy-security` matches the manifest name and uses the relative source `./integrations/ide/claude-code`; see the [official marketplace guide](https://code.claude.com/docs/en/plugin-marketplaces). Run `claude plugin validate . --strict` from the repository root to check it. Bump `version` in the manifest for every release, because installed users stay on the pinned version until it changes. The manifest also carries the directory listing fields Anthropic's directory reads (`homepage`, `supportUrl`, `privacyPolicyUrl`, `termsOfServiceUrl`, `icon`); Claude Code ignores them at load time and the packager requires HTTPS URLs and a contained icon. Publication to any public directory was not performed.

## Migration from 3.3.x

3.4.0 only refreshes the packager's tool catalog (104 to 120 hosted tools). Three new record-changing tools (`invoke_worker`, `ack_worker_inbox`, `provision_channel_thread`) are withheld from the agents and never pre-approved by a skill, so the agents now withhold twelve tools. No tool, command, skill or agent was renamed and `.mcp.json` is unchanged. Update with `claude plugin update cloy-security@cloy-plugins`, then `/reload-plugins`.

## Migration from 3.2.x

3.3.0 extends the `insurance-posture` skill with four read-only cyber insurance posture tools (stay-valid score, insurability score, warranty status, material changes; the catalog grew from 100 to 104 tools). No tool, command, skill or agent was renamed, the agents still withhold exactly the same nine tools, and `.mcp.json` is unchanged. Update with `claude plugin update cloy-security@cloy-plugins`, then `/reload-plugins`.

## Migration from 3.1.x

3.2.0 adds the `services-delivery` skill (seven read-only Cyber Services tools; the catalog grew from 93 to 100 tools) and aligns the documentation with the server's conformance changes. No tool, command, skill or agent was renamed, the agents still withhold exactly the same nine tools, and `.mcp.json` is unchanged. Update with `claude plugin update cloy-security@cloy-plugins`, then `/reload-plugins`.

## Migration from 3.0.x

3.1.0 adds five skills, `disallowedTools` on the eight agents, a `repository` field and keywords, and marketplace `owner.url` and `tags`. No tool, command or skill was renamed and `.mcp.json` is unchanged. Update with `claude plugin update cloy-security@cloy-plugins`, then `/reload-plugins`.

## Migration from 2.x

Remove this plugin’s old API-key/JWT shell configuration. Use native account linking instead. Old REST polling/activity hooks and nested agent files were replaced with default flat plugin components. The plugin no longer installs an unverified npm MCP launcher. There is no replacement automatic activity upload.

The installed CLI reports manifest validation only; the local tests separately parse every component frontmatter and enforce the flat layout. Validation establishes package structure. A deployed HTTPS endpoint, real issuer linking, approved asset execution, findings and cancellation must still be verified through the actual host before a release is declared operational.
