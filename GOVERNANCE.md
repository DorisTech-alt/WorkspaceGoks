# Goks governance and project-safety layer

This layer extends Workbench with local, versioned policy records and project safeguards.

## Rules library

Open **Rules & project safety** in the left sidebar. Rules are stored under `governance/rules/`; previous versions are retained under `governance/rule-versions/`. Supported authorities include owner-defined, project and organization rules; legal and regulatory sources; contracts; industry standards; platform policies; referral and affiliate requirements; event and venue requirements; accessibility rules; software licenses; and security policies.

Rules have a source type, scope, severity, version, effective and review dates, source URL, notes and optional preflight questions. Active rules applicable to the current workspace are added to the assistant's system context. Owner security rules are explicitly treated as a non-overridable security baseline. Potential conflicts are surfaced for human review rather than silently reconciled.

The initial owner baseline covers credential protection, approval boundaries, untrusted research and truthful validation reporting. Code-level protection blocks known credential paths at every file-access level, redacts common secret formats in command output, and rejects several common hard-coded token/private-key formats in generated files. Pattern-based detection is not a substitute for an operating-system credential manager or a full secret scanner. MCP secret values must use environment-variable references such as `${GITHUB_TOKEN}`; a Windows Credential Manager integration is not included yet.

## Research records

Use **Current web research** in the control centre or the `research_current` assistant tool. Network research requires approval. Each record stores the query, source title, URL, URL-host publisher hint, retrieval time, excerpt, any version/effective date found in the excerpt, suspicious-instruction flags, assumptions and open questions. Likely official and standards domains are ranked ahead of general domains where the search provider returns them.

The current implementation captures search-result excerpts, not full verified copies of the source pages. Publisher identity, versions and effective dates may remain unknown. Potential excerpt conflicts are heuristic warnings. Open the original primary source, verify its current version and effective date, and review conflicts before treating a result as a compliance conclusion. Research content is untrusted evidence and never changes owner rules.

## Project protection

Project preflight reports the current Git branch and working-tree status, common local instruction files, available development tool versions, applicable rules and their preflight questions. Approved assistant file edits first create a pre-edit ZIP checkpoint. If the checkpoint cannot include an existing target file, the edit is blocked rather than proceeding without a recoverable baseline. Checkpoints exclude Git metadata, generated build folders and known credential files.

### Post-change validation and recovery

After a successful assistant `write_file` batch, Goks automatically runs bounded checks and stores a dated validation report. Current checks include Python syntax parsing, JSON parsing, Node.js syntax checks for standalone and inline JavaScript when Node is installed, basic HTML accessibility semantics (duplicate IDs, image alt text and labelled form controls), and a high-confidence credential-pattern scan. These checks do not execute project application code. The report records each check, duration, outcome, findings and limitations.

When the project contains a recognizable test, lint, type-check or build script, Goks lists the detected command but does not run it automatically. The user must approve each command. Approved commands execute without a shell and with common secret-bearing environment variables removed, but project test code is still arbitrary code and is not OS-sandboxed; network access is not blocked by this implementation. The interface warns before execution. Commands that time out or return non-zero are reported as failures. Failed commands can be retried after a fix.

A failed validation does not permit Goks to claim success. The report offers a change-scoped rollback. Rollback creates a safety checkpoint of the current project first, restores only files recorded as changed in that assistant edit session, and removes files that were newly created in that session. It does not reset unrelated files or the Git branch. If a tracked target was not safely captured, rollback reports the problem rather than silently deleting it. The older general checkpoint restore remains available and retains its original behavior of not deleting files created after its checkpoint.

Manual validation can be started from the project safety panel, but it has no pre-edit baseline and therefore cannot roll back earlier manual edits. Automatic checks remain limited: HTML parsing is not browser testing; syntax checks do not prove runtime behavior; dependency advisories, full static security analysis, formatting, accessibility screen-reader checks, mobile layouts, and real platform builds require separate tools or approved project commands. No functional test is described as passed unless its approved command actually ran and returned success.

The preflight checks a bounded set of common instruction files, dependency manifests and tools; it is not a complete discovery of every framework, command or dependency. A ZIP checkpoint is a file backup, not a Git commit or branch checkpoint.

## Permission levels

1. **Read-only inspection** — inspect files and project metadata.
2. **Safe development commands** — bounded local checks and non-destructive commands.
3. **Approved file edits** — create or update project files after approval.
4. **Package installation and network access** — requires approval.
5. **Deployment, system changes and destructive actions** — requires explicit approval.

Shell commands, file writes, research, hosted image generation and checkpoint creation pass through approval cards. Connected MCP tools may be exempt only where the user has explicitly configured an `autoApprove` pattern. This is an initial permission layer; it does not yet provide a complete sandbox for arbitrary shell commands or every third-party tool.

## Audit and API

Audit records are stored in `governance/audit.jsonl`. Research records and checkpoints are stored in the same local data area. Main endpoints are under `/api/governance/*` and `/api/projects/*`. The control centre is served locally and remains protected by the existing localhost host check.

## Design Library additions

Five reusable governance patterns were added: versioned rule card, research source card, permission level card, project checkpoint card and action audit entry. The Design Library UI now has a clearer hierarchy, improved spacing, responsive layouts, stronger focus states and redesigned preview surfaces. Its export manifest records project/version, source commit when available, tool and dependency information, model versions, licenses, build command, output files and known limitations.

## Enforcement and export scope

Natural-language rules are versioned, scoped and injected into the assistant context; arbitrary legal or contractual language is not yet a general-purpose machine-verifiable policy language. Concrete baseline controls (credential paths, recognized secret patterns, approval gates and checkpoint safeguards) are enforced in code. Other rules must be reviewed during preflight and before the relevant work.

The current Design Library export implements HTML, CSS, JSON design tokens, CSS variables, a Flutter/Dart theme, Markdown documentation and a versioned ZIP. React/TypeScript, Tailwind, Godot, Blender, generated test suites, screenshot capture, Git-ready bundles and APK/build-report exports remain planned work and are labelled as such in the export manifest.


## Change tracking for shell and connected tools

- Approved shell commands create a pre-command ZIP checkpoint and a fingerprint-only baseline for eligible files inside the active Workbench workspace. After the command exits, Goks compares file hashes and creates a validation session for detected changes. This command-level before/after mechanism is still scoped to the active workspace.
- The registered-folder Change Protection monitor separately covers the active workspace and additional folders the user explicitly registers. With `watchdog` installed, it receives create/modify/delete/move notifications during long-running development sessions and performs periodic reconciliation scans. Static validation is debounced while the process is running; a final validation also runs when the process exits or is stopped.
- The process list shown with an event is contextual only. A matching PID does not prove which process caused a particular file write. Changes made by other applications in registered folders are still detected, but attribution may remain unknown.
- A detected shell-command edit uses change-scoped rollback if every changed existing file was included in the pre-command checkpoint. Registered-folder restores use content snapshots and first create a safety checkpoint. Both refuse to overwrite a later conflicting edit.
- Each registered folder is bounded by the monitoring limits documented below. VCS metadata, generated folders, symlinks, known credential paths, files with recognized credential patterns, oversized files and files beyond capacity are excluded or marked as not protected. Unregistered folders remain outside automatic monitoring. The shell command fingerprint baseline itself remains scoped to the active workspace.
- Potentially mutating connected-service tools are recorded as external operations. Local ZIP checkpoints cannot reverse remote effects. GitHub and GitLab currently support approval-gated commit reverts and single-file restoration from a historical commit as new commits; other remote effects (including issue edits, deployments, database writes and releases) still require their own provider recovery controls.
- The fingerprint baseline stores hashes, not file contents. A checkpoint is still created before an approved shell command because the command may edit many files.


## Registered-folder monitoring and live local recovery

The Change Protection panel automatically registers the active workspace and lets the user register additional existing project folders. Only explicitly registered folders are monitored. When `watchdog` is installed, filesystem notifications capture file create, modify, delete and move events; a 15-second reconciliation scan checks for missed notifications. If the event observer is not installed or cannot start for all roots, the monitor falls back to 3-second polling. Polling can miss a file created and deleted between scans; the event-driven backend reduces this limitation but is not a forensic-grade filesystem journal.

Monitoring is bounded to 10,000 eligible files per folder, 25 MB per file, and 512 MB of retained snapshot blobs. VCS/generated directories, symlinks, known credential locations and names, and files containing recognized credential patterns are excluded. Oversized, protected or inaccessible existing files are surfaced as tracking-suspended/unavailable rather than being mistaken for deletions. When a size, file-count or snapshot-store limit is reached, the UI reports the coverage gap and does not promise a file restore. Every restore verifies snapshot integrity, refuses to overwrite later file edits, and first creates a safety ZIP checkpoint.

Filesystem changes in registered roots are coalesced into a short quiet window and receive live static project validation. Project-defined tests are detected but not automatically executed; each test command still needs explicit approval. A server's active PID is shown as contextual metadata, not proof that it caused a specific change. Process-exit validation provides an additional final project check. `watchdog` is included in `requirements.txt`; run setup again on an existing Python installation to install it if missing.

Additional folders are managed through `/api/projects/monitored-folders`; detected changes are available at `/api/projects/monitored-changes`; restore requires an explicit `confirmed: true` request. Local folder monitoring does not reverse provider, deployment, database or other remote effects.

### Provider-side Git recovery

The control centre includes an approval-gated commit revert and single-file restore for GitHub and GitLab. Commit revert uses the provider API to create a new compensating commit. Single-file restore reads content from a specified historical commit and writes it to the target branch as a new commit; it is limited to files up to 1 MB. Neither operation force-pushes or rewrites existing history. GitHub requires `GOKS_GITHUB_TOKEN` (or `GITHUB_TOKEN`) with repository contents write permission. GitLab requires `GOKS_GITLAB_TOKEN` (or `GITLAB_TOKEN`) with repository write permission and the exact target branch. Tokens are read from the process environment and are not entered into the UI or written to Goks settings.

The user must enter the provider, repository/project path, full historical/target commit SHA, file path (for file restore), target branch and explicitly confirm the remote change. Branch protections, conflicts, rate limits or missing permissions can block the provider action. A successful commit does not reverse deployments, database writes, notifications, releases, issue changes or other side effects. Review the resulting commit, CI and deployment state. No adapter is yet provided for issue fields, deleted branches, releases, deployment rollback or database recovery.

## Professional UI/UX Design Library

The project-owned Design Library now contains 11 responsive HTML/CSS page templates for e-commerce, trading, wallets, SaaS, agency websites and software project dashboards; 39 reusable interface components; five light/dark industry theme presets; and seven UX playbooks covering checkout, wallet transfer safety, trading risk, SaaS dashboards, responsive layouts, accessible forms and visual quality. Search, preview and export these files from the Design Library. The AI design tools can search and read templates and UX playbooks before generating a page. Developer exports include templates, presets and playbooks.

On installed Windows builds, the seeding step copies newly bundled library files recursively into the user's data folder without overwriting files that already exist there, preserving user customizations. The templates are frontend starters only; they do not implement real payments, wallet custody, trading execution, brokerage, authentication or backend business logic. Basic static accessibility and colour contrast checks are not a substitute for browser, keyboard, screen-reader and usability testing.
