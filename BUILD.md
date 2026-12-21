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

## Guided AI model downloads

Open **Settings → Models** and choose a friendly card such as **Everyday assistant**, **Coding helper**, **Reasoning starter**, or **Image understanding**. You do not need to type an Ollama model tag. Workbench checks the current free RAM and disk space, shows an estimated download size and warns when the selected model may be too large. Press **Download model** to begin; progress is shown and the model is added to the chat selector when Ollama finishes.

The recommendations are based on approximate resource guidance, not a benchmark. Actual speed and memory use depend on your processor, context length, other running applications and Ollama configuration. Downloading a model is optional and can use several gigabytes of data and disk space. The Hugging Face GGUF browser and manual Ollama tag entry remain available under **Advanced**.

## Android laptop companion

A separate Android companion APK can connect to Workbench running on the Windows laptop. It is not a cloud service and it does not run the Python/Ollama backend on Android.

1. Install Workbench on Windows and start it.
2. Open **Settings → Connections → Connect your phone to this laptop**.
3. Press **Enable phone pairing**. Workbench shows a private IPv4 address and a six-digit pairing code that expires after 15 minutes.
4. Install **WorkspaceGoks Companion** on the Android phone. Put the phone and laptop on the same trusted private Wi-Fi network.
5. Enter the laptop IPv4 address and the one-time code in the companion and confirm the connection.
6. Use **Disable laptop access** in Workbench to revoke the phone session. The companion also has a Disconnect control.

Laptop access is off by default and is limited to one paired phone. The companion asks for network access only; it does not request broad file/storage, contacts or location permissions. The laptop's Workbench access scope and approval rules still apply. The companion connection currently uses HTTP on the trusted local Wi-Fi network, so do not use it on public Wi-Fi or networks you do not trust. If Windows Firewall prompts, allow Workbench on **Private networks only**, not Public networks.

The APK produced by the CI workflow is a debug/test build for direct installation and evaluation. A Play Store release needs a separately managed release signing key and a reviewed production distribution process.

## Local Model Store

The Models settings tab includes a Hugging Face GGUF browser and a resumable download queue. Downloads are stored under the Workbench data directory in `models/`; partial files are stored in `models/.partial/` and job state in `model_downloads.json`. Up to two model files download concurrently by default (configurable with `WORKBENCH_MODEL_DOWNLOADS`, maximum three) to balance throughput and low-memory use. Pause preserves the partial file; Resume requests the remaining byte range when the host supports HTTP Range. Completed files can be registered with Ollama using `ollama create`.

The catalogue uses the public Hugging Face model and repository-tree APIs. Private or gated repositories are not supported in this first pass. Model files are large: confirm available disk space before downloading. A downloaded GGUF file is not automatically loaded into RAM; it becomes an Ollama model only after the user chooses Install.

## Governance and project safety

The **Rules & project safety** area provides versioned rules, source-tracked research records, project preflight, ZIP checkpoints, restore with a safety backup, permission-level descriptions and an audit trail. See `GOVERNANCE.md` for the current scope and limitations.


## Post-command change validation and Change Protection

Approved shell commands create a pre-command ZIP checkpoint and a fingerprint-only baseline for eligible files inside the active Workbench workspace. Changes detected after a command are sent to the validation engine. Long-running development servers are monitored while they run; filesystem events are grouped into a short quiet window and checked with static project validation. A final project validation is also run when the process exits or is stopped. Project-defined tests are identified but never run without explicit approval. A process listed beside an event is context, not proof that it caused the edit.

The **Rules & project safety** panel monitors the active workspace and additional folders explicitly registered by the user. When `watchdog` is installed, notifications capture create, modify, delete and rename events immediately, with a periodic reconciliation scan every 15 seconds. If filesystem notifications cannot be started, Goks uses a 3-second polling fallback. A fallback scan can still miss a file created and deleted between scans; event-driven monitoring substantially reduces this gap but is not a forensic filesystem journal.

Monitoring is bounded: a maximum of 10,000 eligible files per registered folder, 25 MB per file, and 512 MB total retained snapshot blobs. VCS metadata, generated folders, symlinks, credential-related paths, and files containing recognized credentials are excluded. Oversized or inaccessible files are surfaced as tracking-suspended/unavailable events and are not falsely recorded as deletions. Files not retained due to a size, file-count or storage cap have no file-level restore point; the control centre shows the coverage and snapshot-store status. Every successful restore verifies the saved hash, refuses to overwrite a newer edit, and first creates a safety ZIP checkpoint.

`watchdog` is listed in `requirements.txt` and installed by `setup.bat` and `build.bat`. On an existing installation, run setup again or install the requirement in the app's Python environment to enable event notifications. The watcher only covers explicitly registered roots. It does not monitor every folder on the computer or reverse external database, deployment or hosted-service effects.

## Provider-side recovery

The control centre supports two authenticated GitHub/GitLab compensating actions: create a provider-side revert commit for a full commit SHA, or restore one repository file from a known historical commit into a target branch. Both create new commits and never force-push or rewrite history. The single-file adapter is limited to files up to 1 MB and requires the exact target branch. Configure `GOKS_GITHUB_TOKEN` or `GOKS_GITLAB_TOKEN` before launching Goks; tokens are read from the process environment, not entered into the UI or written to settings. Use narrowly scoped repository write permissions and confirm each remote write.

These adapters do not restore arbitrary issue fields, deleted branches, release metadata, deployments, databases, notifications or other external side effects. A provider may reject a revert or file write because of conflicts, permissions or branch protections. A returned commit SHA means the provider created the commit, not that the application, CI or deployment is healthy. Review the commit and run the relevant checks.

## Professional UI/UX Design Library

The Design Library now includes reusable HTML/CSS and guidance files under `libraries/design-system/`:

- **11 page templates:** e-commerce storefront, product detail and admin; trading terminal and trading-bot dashboard; wallet overview and transfer; SaaS analytics and pricing; agency website; software project dashboard.
- **39 components:** including product cards, wallet balance, market ticker, risk limits, transactions, pricing cards, navigation, forms, order status and confirmation summaries.
- **5 light/dark theme presets:** Commerce Atelier, Fintech Terminal, Wallet Modern, SaaS Indigo and Creative Studio. The colour contrast checker reports the text and control pairs.
- **7 UX playbooks:** checkout, wallet transfer safety, trading risk controls, SaaS dashboards, responsive layouts, accessible forms and a visual quality checklist.

Search and preview these from **Design library** in the app. The assistant can also search the library and read a page template or UX playbook before generating a design. Templates can be exported individually as an editable HTML/CSS ZIP; **Export for developers** now includes the page templates, theme presets and playbooks too. New bundled library files are copied additively into `%APPDATA%\Workbench\libraries` on app update, preserving files that users have already customised.

These are front-end starter layouts and interaction guidance, not a working commerce, brokerage, wallet or payment backend. Product, account and market figures are sample content. Real authentication, authorization, payment processing, custody, trading execution, market data, server-side validation, regulatory and security requirements must be implemented and tested separately. The templates have passed Goks' basic static accessibility checks and all five presets pass its colour contrast checks; this is not a substitute for browser, keyboard, screen-reader or usability testing.

## Visual Design Studio

Goks now includes a Visual Design Studio beside the Design Library. It composes editable sections, headings, text, buttons, images and product cards; previews phone, tablet and desktop widths; saves design documents; and exports an HTML/CSS project ZIP for VS Code. Local image uploads are stored in the active workspace under `design-assets/` and included in project exports.

Image search uses Openverse with commercial-use licence filtering. Unsplash search is optional and requires a server-side `UNSPLASH_ACCESS_KEY`. See [DESIGN_STUDIO.md](DESIGN_STUDIO.md) for configuration, attribution, licence details, API routes and VS Code handoff behaviour. The AI can search images through the `design_asset_search` tool and use the resulting source and attribution metadata when writing code.

## Advanced Visual Design Studio

The Visual Design Studio supports nested section layers, canvas and layer-panel drag-and-drop, whole-subtree reorder/duplicate/delete, saved reusable design components, and a React/Vite ZIP export. See [DESIGN_STUDIO.md](DESIGN_STUDIO.md) for the editor workflow and React project structure.

The React export can be opened in VS Code and run with `npm install`, `npm run dev`, and `npm run build`. The quality workflow builds one generated React/Vite export to verify that the handoff is executable.
