---
name: cloudflare
description: Deploy and manage Cloudflare Workers, Pages, D1, R2 and KV with wrangler, plus API token safety.
enabled: true
---

Commands (wrangler)
- `npx wrangler login`, then `npm create cloudflare@latest` to scaffold.
- `npx wrangler dev` runs locally, `npx wrangler deploy` ships a Worker, `npx wrangler tail` streams logs.
- Pages: `npx wrangler pages deploy ./dist --project-name <name>`.
- D1: `npx wrangler d1 create <db>`, `npx wrangler d1 execute <db> --remote --file=schema.sql`.
- KV and R2: `npx wrangler kv namespace create <name>`, `npx wrangler r2 bucket create <name>`.
- Secrets: `npx wrangler secret put NAME`. Never put secrets in wrangler config.

Rules
- Bindings (KV, D1, R2, Queues) are declared in the wrangler config file and read from `env` in the fetch handler.
- Workers are not long-running Node servers. Use the fetch handler style, and enable the `nodejs_compat` flag if you need Node APIs.
- Use a scoped API token (not the global API key), kept in the CLOUDFLARE_API_TOKEN environment variable.
- If an MCP server named cloudflare is connected, use mcp_tools and mcp_call for account tasks.
