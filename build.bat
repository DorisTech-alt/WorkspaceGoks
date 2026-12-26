@echo off
setlocal
cd /d %~dp0
echo === Building the Workbench installer ===

where python >nul 2>nul
if errorlevel 1 (
  echo Python 3.11 or 3.12 is required. Install it from python.org and tick "Add python.exe to PATH".
  pause
  exit /b 1
)

if not exist .buildenv python -m venv .buildenv
call .buildenv\Scripts\activate
python -m pip install --upgrade pip >nul
pip install -r requirements.txt pywebview pyinstaller
if errorlevel 1 goto fail

echo === Running Workbench unit tests ===
python -m unittest discover -s tests -v
if errorlevel 1 goto fail

python -m PyInstaller --noconfirm --clean --name Workbench --windowed --icon assets\workbench.ico ^
  --add-data "static;static" --add-data "skills;skills" --add-data "knowledge;knowledge" --add-data "libraries;libraries" --add-data "governance;governance" --add-data "mcp.example.json;." --add-data "GOVERNANCE.md;." ^
  --collect-submodules uvicorn --collect-submodules ddgs --collect-submodules anyio --collect-data docx --collect-all webview --collect-all watchdog --collect-all psutil ^
  --add-data "PRODUCT-RIGHTS.md;." --version-file version_info.txt app.py
if errorlevel 1 goto fail

if not exist "Dockerfile.academy-python" goto fail
if not exist "PYTHON_PRACTICE_SETUP.md" goto fail
copy /y "Dockerfile.academy-python" "dist\Workbench\Dockerfile.academy-python" >nul
if errorlevel 1 goto fail
copy /y "PYTHON_PRACTICE_SETUP.md" "dist\Workbench\PYTHON_PRACTICE_SETUP.md" >nul
if errorlevel 1 goto fail

set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" goto installer

echo.
echo The app itself is built: dist\Workbench\Workbench.exe
echo To also make the installer, run:  winget install JRSoftware.InnoSetup
echo then run build.bat again.
pause
exit /b 0

:installer
"%ISCC%" installer.iss
if errorlevel 1 goto fail
echo.
echo Done. Your installer is installer\WorkbenchSetup.exe
pause
exit /b 0

:fail
echo.
echo The build failed. Scroll up for the first error message.
pause
exit /b 1
