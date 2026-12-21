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

- Approved shell commands create a pre-command ZIP checkpoint and a fingerprint-only baseline for eligible files inside the active Workbench workspace. After the command exits, Goks compares file hashes and creates a validation session for detected changes.
- Long-running development servers are compared when the process exits or is stopped. Their changes are validated then, not continuously while the server is running.
- A detected shell-command edit uses the same change-scoped rollback as a Goks file edit, provided every changed existing file was included in the checkpoint. If a changed original file was excluded from the checkpoint, rollback is disabled and the report explains why.
- Fingerprinting and rollback exclude VCS metadata, generated folders, symlinks, known credential paths, files with recognized credential patterns, and files larger than the checkpoint limit. Changes outside the active workspace are not tracked by this local engine.
- Potentially mutating connected-service tools are recorded as external operations. Local validation may run, but local rollback is unavailable for remote effects. For GitHub and GitLab commit changes, use the provider-side revert-commit adapter described below. Other remote effects (including issue edits, deployments, database writes and releases) still require their own provider recovery controls.
- The fingerprint baseline stores hashes, not file contents. A checkpoint is still created before an approved shell command because the command may edit many files.


## Registered-folder monitoring and live local recovery

The Change Protection panel automatically registers the active workspace and lets the user register additional existing project folders. Only explicitly registered folders are monitored. A lightweight polling worker checks them every three seconds; it avoids rereading unchanged files by comparing size and modification time, and hashes/saves changed eligible files. It detects created, modified and deleted files and retains the previous eligible file bytes in the local change-protection store. The UI can restore a prior file version or remove a file that was created after the baseline. Every restore first creates a safety ZIP checkpoint of the monitored folder and verifies the retained snapshot hash.

Monitoring excludes VCS and generated directories, symlinks, known credential locations and names, recognized secret-pattern files, and files larger than 10 MB. It caps each root scan at 5,000 files. These are bounded local safeguards, not a forensic-grade filesystem journal: a file created and deleted entirely between polls can be missed; filesystem timestamps can be manipulated; excluded files are not recoverable through this monitor; and snapshots consume disk space. Stop monitoring a folder when it is no longer needed. Monitoring history remains on disk when monitoring is disabled.

The active workspace is monitored while a development server is running, rather than waiting until process exit. The existing process-exit validation still runs when the server stops. Continuous monitoring records file-level changes and permits restoring the last observed version, but it does not attribute a write with certainty to a particular child process. The server's final validation session remains the project-wide validation record.

Additional folders are managed through `/api/projects/monitored-folders`; detected changes are available at `/api/projects/monitored-changes`; restore requires an explicit `confirmed: true` request. Local folder monitoring does not reverse GitHub/GitLab, deployment, database, or other remote side effects. Those require provider-specific authenticated recovery adapters and are not implemented by this local monitor.


### Provider-side Git recovery

The control centre includes an approval-gated commit revert action for GitHub and GitLab. It calls the providers' fixed HTTPS APIs and creates a new compensating revert commit; it never force-pushes or rewrites branch history. GitHub requires `GOKS_GITHUB_TOKEN` (or `GITHUB_TOKEN`) with repository contents write permission. GitLab requires `GOKS_GITLAB_TOKEN` (or `GITLAB_TOKEN`) with repository write permission and the exact target branch. Configure these variables in the environment before launching Goks; tokens are not entered into the UI or written to Goks settings. Use a narrowly scoped token and protect the machine account that owns it.

The user must supply the repository/project path and full commit SHA and confirm the remote action. GitHub accepts `owner/repository`; GitLab accepts a namespace/project path. The provider may reject a revert because of permissions, protected branches, conflicts or unsupported commit types. Goks reports provider errors and does not claim recovery unless the provider returns a recognizable new commit SHA. A successful revert commit does not reverse deployments, database writes, notifications, releases, or other external side effects. Review the new commit, CI and deployment state. This first adapter reverts commits only; it does not yet restore arbitrary GitHub/GitLab issue fields, deleted branches, releases or deployments.
