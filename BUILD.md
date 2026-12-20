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
