---
name: gitlab
description: Work with GitLab using git and the glab CLI: merge requests, CI pipelines, variables, and self-managed hosts.
enabled: true
---

Commands
- `glab auth login` (add `--hostname gitlab.example.com` for self-managed)
- `glab repo create`, `glab mr create --fill`, `glab mr list`
- `glab ci status`, `glab ci view`, `glab issue create`

CI
- Pipelines are defined in .gitlab-ci.yml with stages and jobs. Prefer `rules:` over only/except.
- Store secrets as CI/CD variables (Settings, CI/CD) and mark them masked and protected.

Rules
- Same hygiene as GitHub: no secrets in commits, scoped tokens (read_api, write_repository), rebase before push.
- If a GitLab MCP server is connected, use mcp_tools and mcp_call for project and merge request queries.
