# Building the Workbench installer

## Option A: on your Windows laptop
1. Install Python 3.11 or 3.12 (tick "Add python.exe to PATH") and Inno Setup: `winget install JRSoftware.InnoSetup`
2. Double-click `build.bat`
3. Your installer appears at `installer\WorkbenchSetup.exe`

## Option B: free cloud build (no installs on the laptop)
1. Put this folder's contents in a GitHub repository (the repo root should contain `app.py`).
2. On GitHub open Actions, then "Build Windows installer", then Run workflow.
3. When it finishes, download the `WorkbenchSetup` artifact from the run page.

## After installing
- Program files: installed per user (or Program Files if you choose all users).
- Your data: `%APPDATA%\Workbench` (chats, skills, knowledge, settings, workbench.log)
- Files the assistant works in: `Documents\Workbench`
- Uninstalling keeps your data. Delete those folders by hand to remove everything.
- Needs Ollama (ollama.com) and the Microsoft WebView2 runtime (already on Windows 11 and most Windows 10).

## Local Model Store

The Models settings tab includes a Hugging Face GGUF browser and a resumable download queue. Downloads are stored under the Workbench data directory in `models/`; partial files are stored in `models/.partial/` and job state in `model_downloads.json`. Up to two model files download concurrently by default (configurable with `WORKBENCH_MODEL_DOWNLOADS`, maximum three) to balance throughput and low-memory use. Pause preserves the partial file; Resume requests the remaining byte range when the host supports HTTP Range. Completed files can be registered with Ollama using `ollama create`.

The catalogue uses the public Hugging Face model and repository-tree APIs. Private or gated repositories are not supported in this first pass. Model files are large: confirm available disk space before downloading. A downloaded GGUF file is not automatically loaded into RAM; it becomes an Ollama model only after the user chooses Install.

## Governance and project safety

The **Rules & project safety** area provides versioned rules, source-tracked research records, project preflight, ZIP checkpoints, restore with a safety backup, permission-level descriptions and an audit trail. See `GOVERNANCE.md` for the current scope and limitations.


## Post-command change validation

Approved shell commands are checkpointed and fingerprinted before execution. Goks continuously monitors the active workspace and any additional folders explicitly registered in the Change Protection panel. A three-second bounded polling worker detects eligible created, modified and deleted files and retains previous versions for explicit file-level restore; every restore first creates a safety ZIP checkpoint. Long-running development servers are monitored while running, with project validation still performed when they stop or exit. The monitor excludes credential-like, generated, symlinked and oversized files and may miss a file created and deleted between polling intervals. Remote connected-service mutations are audited as external operations. The GitHub/GitLab commit recovery panel can create a provider-side revert commit when the relevant token is configured; other provider effects still require their own recovery controls.


### Registered folders and remote recovery

The Rules & project safety panel now monitors the active workspace and explicitly registered external project folders. It polls every three seconds, retains eligible previous file versions and provides safety-checkpointed file restore. The same monitor remains active while development servers run; project-wide validation still runs at process exit. For remote commit recovery, configure `GOKS_GITHUB_TOKEN` or `GOKS_GITLAB_TOKEN` before launching the app, then use the GitHub/GitLab recovery panel with a full commit SHA. Remote recovery creates a new provider-side revert commit and never force-pushes. See `GOVERNANCE.md` for token permissions, exclusions and limitations.
