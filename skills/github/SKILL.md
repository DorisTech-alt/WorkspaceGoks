---
name: github
description: Work with GitHub using git and the gh CLI: repos, branches, pull requests, issues, Actions, and token safety.
enabled: true
---

Commands
- `gh auth login`, `gh repo create <name> --private --source=. --push`
- `gh pr create --fill`, `gh pr list`, `gh pr checkout <n>`, `gh issue list`, `gh issue create`
- `gh run list`, `gh run view --log-failed` to see why a workflow failed

Workflow
- One branch per change: `git switch -c feat/x`, small commits, `git push -u origin HEAD`.
- Before every commit, read `git status` and `git diff --staged`.
- `git pull --rebase` before pushing to avoid rejected pushes.

Rules
- Never commit .env files or keys. If a secret was pushed, rotate it first, then clean the history.
- Use fine-grained personal access tokens limited to the repos needed. Prefer read-only unless writing is required.
- Actions workflows live in .github/workflows/*.yml and read secrets as `${{ secrets.NAME }}`.
