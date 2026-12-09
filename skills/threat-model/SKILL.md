---
name: threat-model
description: Build an evidence-based threat model from CLOY asset information and authorized assessment findings.
---

Use tools from the plugin’s `cloy-security-api` MCP server. Claude Code exposes each one as `mcp__plugin_cloy-security_cloy-security-api__<tool>`, where `<tool>` is the canonical name used below; if the tools are deferred, load them through tool search by that name. Never invent a server or connection identifier. If the server is unavailable or not yet linked, use `/mcp` to diagnose or authenticate it and report the failure. Do not fall back to credential-bearing shell requests.

Use `get_assets` and, where relevant, `get_findings` or exact run results to ground the model in known assets and evidence. Describe trust boundaries, attack paths, assumptions and mitigations. Distinguish inferred threats from observed findings. If a new assessment is requested, discover a suitable persona and follow the security-scan skill rather than inventing a separate threat-model API.
