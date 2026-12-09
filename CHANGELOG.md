# Changelog

## 1.0.0 - 9 December 2026

Versioning reset: versioning restarts at 1.0.0 for the first public release; earlier internal numbers (3.x) were never published. MIT `LICENSE` added and declared in the manifest. No tool, skill or command change.

Earlier internal history, kept for reference:

## 3.4.1 - 9 December 2026

Packaging release, no tool, skill, agent or command change.

- Default MCP endpoint is now `https://mcp.clovinsec.com/api/v1/mcp` (`.mcp.json`, README, `/cloy:configure`, packager contract). The server's protected-resource and authorization-server metadata name the `mcp.` host as the resource and issuer, so pointing a client at the `api.` host produced a resource mismatch. `api.clovinsec.com` still reaches the same backend; override with `CLOY_MCP_URL`.

## 3.4.0 — 11 November 2026

Minor release: the hosted server added 16 tools since 3.3.0 (catalog 104 to 120). No tool, command, skill or agent was renamed or removed.

- Packager: `KNOWN_TOOLS` refreshed to the 120-tool backend catalog; tests pin the count at 120.
- Three of the new tools change records (`invoke_worker`, `ack_worker_inbox`, `provision_channel_thread`): they are added to `MUTATING_TOOLS`, so no skill may pre-approve them and the agents withhold them. The other 13 are read-only (worker directory and inbox reads, data security and residency reads) and are not wired into any skill yet.
- Drafted by the lane I QA session; owner review before release.

## 3.3.0 — 6 November 2026

Minor release: four new read-only hosted tools are an additive shipped capability (semver minor, not a 3.2.1 patch). No tool, command, skill or agent was renamed or removed and `.mcp.json` is unchanged.

- Extend the read-only `insurance-posture` skill with the four cyber insurance posture tools the hosted server added (catalog 100 to 104 tools; token scope `insurance:read`, live permission `insurance:view`): `get_insurance_stay_valid_score`, `get_insurance_insurability_score`, `get_insurance_warranty_status` and `list_insurance_material_changes`. They are pre-approved only for the turns in which the skill runs. The skill states that scores are CLOY measures from stored evidence (not insurer ratings), that a null percent or score is never 0 or 100, that not_assessed, stale and attested_only are never met, and that material changes are detections only and never scan, acknowledge or notify a carrier.
- None of the four tools is mutating (all carry `readOnlyHint` true), so the eight agents' `disallowedTools` still withhold exactly the same nine record-changing tools.
- Packager: `KNOWN_TOOLS` refreshed to the 104-tool backend catalog; tests pin the count at 104 and extend the module-coverage check to 46 tools.

## 3.2.0 — 6 November 2026

Minor release: one new skill is an additive shipped capability (semver minor, not a 3.1.1 patch). No tool, command, skill or agent was renamed or removed and `.mcp.json` is unchanged.

- Add the read-only `services-delivery` skill for the seven Cyber Services delivery tools the hosted server added (catalog 93 to 100 tools; token scope `compliance:read`): `list_services_engagements`, `get_services_sla_status`, `get_services_authorization_status`, `get_services_agreement_status`, `get_services_billing_status`, `get_services_delivery_status`, `get_services_guest_inventory`. It pre-approves only those seven reads, states that billing and amount fields are never returned (counts and states only), that reads are tenant-scoped, that results are recorded workflow state and never an engagement outcome or deliverable quality claim, and that `get_services_billing_status` needs `engagements:pay` on the credential owner (the others need `engagements:view`).
- None of the seven tools is mutating (all carry `readOnlyHint` true), so the eight agents' `disallowedTools` still withhold exactly the same nine record-changing tools; the agents inherit the new reads.
- Documentation aligned with the backend MCP conformance changes: protected-resource metadata `scopes_supported` is now the read-only baseline (`*:read`), and write or execute scopes are obtained by `insufficient_scope` step-up through `/mcp`; `run_security_scan` and `create_pipeline_run` are `idempotentHint` true (a repeat with the same `idempotencyKey` has no further effect) with fuller descriptions; the server instructions were rewritten and now cover the Services delivery reads; the server marks only `get_mcp_capabilities` and `list_security_personas` with `anthropic/alwaysLoad` (per-tool hint honoured by Claude Code 2.1.285 or later) and sets `anthropic/maxResultSizeChars` on list and large-result reads, so the plugin still sets no `alwaysLoad` of its own; the server speaks MCP 2026-07-28 stateless mode (`resultType`, `ttlMs`, `cacheScope`) as well as 2025-11-25, 2025-06-18 and 2025-03-26, which Claude Code negotiates without plugin changes.
- `/cloy-security:help` and `/cloy-security:configure` list the new workflow, the baseline-scope and step-up behaviour, and the `engagements:pay` requirement.
- Manifest and marketplace: description and keywords/tags mention Clovin Services delivery. The marketplace entry still carries no `version`.
- Packager: `KNOWN_TOOLS` refreshed to the 100-tool backend catalog (it stays a literal so packaging works without a backend checkout; tests compare it with the checkout when present and pin the count at 100). Tests extend the module-coverage check to 42 tools (35 plus the 7 services reads) and add a services skill test.

## 3.1.0 — 6 November 2026

Minor release: new skills and new manifest/agent fields are shipped additions; no tool, command or skill was renamed or removed and `.mcp.json` is unchanged.

- Add five read-only skills for the specialized-agent modules the hosted server now exposes (93 tools, 35 new): `insurance-posture` (incident notice clocks and policy, coverage, evidence, obligations, renewal and attestation-drift reads, advisory and to be verified with counsel), `ot-posture`, `endpoint-posture`, `ai-governance` and `mcp-control-plane`. Each is grounded in the real tool names and arguments of the backend catalog, pre-approves only the read tools it names through `allowed-tools`, states what the tools never do (no notices, no controller or device commands, no certification claims) and treats `Untrusted`/`untrusted` result text as data.
- Withhold the nine record-changing tools (`create_pipeline_run`, `transition_vulnerability_state`, `link_vulnerability_ticket`, `request_ctem_remediation`, `update_rasp_alert_status`, `propose_rasp_policy`, `quarantine_mcp_server`, `revoke_identity_lease`, `revoke_agent_delegation`) from all eight agents with `disallowedTools`; they stay available to the main session behind Claude Code's normal permission prompts. Agents keep `run_security_scan` and `cancel_pipeline_run`.
- Manifest and marketplace: description covers the module posture reads; add `repository` and module keywords to `plugin.json`, and `owner.url` and `tags` to the marketplace entry. `claude plugin validate --strict` passes on Claude Code 2.1.284 and 2.1.318 for the plugin, its skills, agents and commands, and the marketplace.
- `/cloy-security:help` lists the new workflows and the server's MCP prompts; `/cloy-security:configure` explains automatic client registration, scope challenges and `insufficient_scope` step-up through `/mcp`.
- Packager: validates `allowed-tools`/`disallowedTools` entries against the known catalog, rejects any pre-approved mutating tool, requires agents to withhold exactly the record-changing set, caps skill descriptions at the 1,536-character listing limit, requires the CHANGELOG top entry to match the manifest version and the marketplace entry to match the manifest name and description without its own version, and accepts an HTTPS `repository`. `KNOWN_TOOLS` is verified against the backend catalog (93 tools); tests derive skill, agent and tool expectations from the checkout instead of fixed counts.

## 3.0.2 — 4 October 2026

- Interpret live pipeline-consumer observations, tenant queue states and degraded dependencies accurately.
- Require operator reconciliation for uncertain billing or handoff outcomes before another assessment, including security-scan and status.
- Rebuild the validated native archive for the matching backend robustness changes.
- Add directory listing metadata: publisher Clovin Security LLP, `displayName`, homepage, support, privacy-policy and terms URLs, and a bundled icon; packaging rejects non-HTTPS listing URLs and icons outside the plugin.
- Add a test that compares the packager tool allowlist with backend `MCP_TOOLS` when a backend checkout is available.
- Reconciliation checks read monitoring with `limit` 50, treat a failed runtime read (`runtime.error`, persistence unavailable) or a run missing from the sample as unknown rather than clear, and `/status` no longer attributes the tenant-wide reconciliation count to the requested run.
- Explain how the stop lifts: a CLOY billing operator settles the run from the admin console against its run-tagged ledger row, after which monitoring shows dispatchState `reconciled`. Skills never offer to settle a run themselves.

## 3.0.1 — 4 October 2026

- Correct template discovery to the implemented list/detail tools and document ingestion-format discovery.
- Describe finding summaries accurately; raw run evidence is excluded by the hosted interface.
- Cross-check workflow tool references against the backend catalog and rebuild the validated archive.
- Name the documented plugin tool form `mcp__plugin_cloy-security_cloy-security-api__<tool>` in every skill and command instead of asking Claude to guess the callable.
- Document the required `target`, `assetId` and `idempotencyKey` run inputs and safe handling of a timed-out start; add argument hints to `security-scan`, `findings` and `status`.
- Packaging now rejects any component that names a tool missing from the hosted catalog.
- Add a repository marketplace (`.claude-plugin/marketplace.json`) so the plugin installs with `/plugin install cloy-security@cloy-plugins`.

## 3.0.0 — 3 October 2026

- Replace the unverified local npm launcher with native hosted HTTP MCP and OAuth linking.
- Move eight agent definitions to the flat default layout; remove unsupported agent-directory declaration.
- Route six skills and three commands through the shared backend catalog, approved assets, idempotent execution and exact persisted run IDs.
- Add operations guidance for monitoring, subscription availability, estimates, templates and metrics when exposed by the account catalog.
- Remove automatic activity hooks, shell REST polling and forced main-agent settings.
- Add strict native validation, allowlisted reproducible archives, checksums and scoped package CI.

This replaces the 2.x credential/shell workflow. Hosted identity provisioning and execution readiness remain deployment checks.

## Historical releases

The entries below describe earlier releases and do not represent current runtime behavior.

## [2.0.0] — 2026-03-14

### Added
- **`commands/` directory** — Three new slash commands:
  - `/cloy-security:help` — Full usage guide, all skills and agents listed
  - `/cloy-security:status` — Live connectivity check with HTTP status and session count
  - `/cloy-security:configure` — Interactive credential setup walkthrough
- **`scripts/` directory** — Hook scripts using `${CLAUDE_PLUGIN_ROOT}`:
  - `session-start.sh` — Registers Claude Code session with Cloy API on `SessionStart`
  - `session-end.sh` — Terminates active session on `SessionEnd`
  - `log-activity.sh` — Fire-and-forget activity logger for `PostToolUse` / `UserPromptSubmit`
- `CHANGELOG.md` — This file

### Fixed
- **`hooks/hooks.json`** — Rewrote to match official Claude Code plugin format:
  - Changed array-of-objects structure → `{ "hooks": { "EventName": [...] } }` object format
  - Changed kebab-case event names (`post-tool-use`) → PascalCase (`PostToolUse`)
  - Changed object matchers (`{ "tool_name": "..." }`) → string regex matchers (`"Write|Edit|Create"`)
  - Replaced inline `curl` commands → `${CLAUDE_PLUGIN_ROOT}/scripts/...` references
  - Added `SessionStart` and `SessionEnd` hooks for session lifecycle management
  - Added `UserPromptSubmit` hook for security-related prompt detection
- **All SKILL.md files** — Fixed stale API URL `api.clovinsec.com` → `api.clovinsec.com` (5 files)
- **`agents/security-reviewer/agent.md`** — Fixed stale API URL
- **`.claude-plugin/plugin.json`** — Added explicit component paths (`commands`, `agents`, `skills`, `hooks`, `mcpServers`), added `email` to author, bumped to v2.0.0

---

## [2.1.0] — 2026-03-14

### Added
- **6 new specialized agents** (plugin now has 8 total covering all key personas):
  - `agents/pentester/agent.md` — Offensive security, OWASP Top 10, API security testing
  - `agents/cloud-security/agent.md` — CSPM/CNAPP for AWS, Azure, GCP with IAM + network + storage checks
  - `agents/compliance/agent.md` — SOC2, ISO 27001, PCI-DSS, HIPAA, GDPR, NIST CSF, CIS Benchmarks
  - `agents/threat-intel/agent.md` — CVE research, threat actor profiling, IOC analysis, EPSS scoring
  - `agents/red-team/agent.md` — Adversary simulation, ATT&CK-mapped attack chains, purple team support
  - `agents/forensics/agent.md` — DFIR, log/memory/network/disk forensics, incident timeline reconstruction
- **`scripts/poll-scan.sh`** — Reusable polling helper for skills; `chmod +x`, exits 0/1/2 for completed/failed/timeout
- **`hooks/PostToolUseFailure`** — Logs `tool.error` events to Cloy API on tool failures
- **`hooks/TaskCompleted`** — Logs `task.completed` events when Claude finishes a task

### Fixed
- **`devsecops/agent.md`** — Added full Cloy API integration curl command and 5-point security gate rules (was just a placeholder sentence)
- **`.mcp.json`** — Fixed empty string `""` env vars → `${VAR}` references so MCP server actually reads values from environment; pinned `@cloy/mcp-security-server@latest`

---

## [1.0.0] — 2025-12-01

### Added
- Initial release
- `.claude-plugin/plugin.json` manifest
- 5 skills: `security-scan`, `cloud-security`, `threat-model`, `compliance-audit`, `findings`
- 2 agents: `security-reviewer`, `devsecops`
- `hooks/hooks.json` (PostToolUse activity logging)
- `.mcp.json` MCP server config for `@cloy/mcp-security-server`
- `settings.json` default agent setting
