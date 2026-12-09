---
name: compliance-audit
description: Read CLOY compliance posture or start a supported assessment of an approved asset.
---

Use tools from the plugin’s `cloy-security-api` MCP server. Claude Code exposes each one as `mcp__plugin_cloy-security_cloy-security-api__<tool>`, where `<tool>` is the canonical name used below; if the tools are deferred, load them through tool search by that name. Never invent a server or connection identifier. If the server is unavailable or not yet linked, use `/mcp` to diagnose or authenticate it and report the failure. Do not fall back to credential-bearing shell requests.

For existing posture, use `get_compliance_status` with supported framework filters. For a new assessment, discover the available compliance persona and follow the security-scan skill. Report the service’s evidence and assessment coverage; do not turn a posture summary into a certification claim or invent controls/framework coverage.
