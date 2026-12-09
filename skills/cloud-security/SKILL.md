---
name: cloud-security
description: Assess an approved cloud asset through a supported CLOY security persona.
---

Use tools from the plugin’s `cloy-security-api` MCP server. Claude Code exposes each one as `mcp__plugin_cloy-security_cloy-security-api__<tool>`, where `<tool>` is the canonical name used below; if the tools are deferred, load them through tool search by that name. Never invent a server or connection identifier. If the server is unavailable or not yet linked, use `/mcp` to diagnose or authenticate it and report the failure. Do not fall back to credential-bearing shell requests.

Discover personas and assets through `list_security_personas` and `get_assets`. Select the returned cloud-assessment persona matching the requested scope. Follow the security-scan skill for execution, idempotency, exact run status and evidence retrieval. Do not collect cloud credentials in chat or assume a cloud account is connected merely because its persona is available.
