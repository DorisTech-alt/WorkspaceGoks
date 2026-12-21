"""Where Workbench keeps its files.

Running from source: everything sits next to the code.
Installed app (.exe): the program folder is read-only, so user data lives in %APPDATA%\\Workbench
and the working folder the assistant sees is Documents\\Workbench.
"""
import os
import shutil
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
BUNDLE = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)).resolve()   # bundled defaults, read-only

if os.getenv("WORKBENCH_HOME"):
    DATA = Path(os.environ["WORKBENCH_HOME"]).resolve()
elif FROZEN:
    DATA = (Path(os.environ.get("APPDATA") or Path.home()) / "Workbench").resolve()
else:
    DATA = BUNDLE

WORKSPACE_DEFAULT = (Path.home() / "Documents" / "Workbench") if FROZEN else (DATA / "workspace")
NOWIN = 0x08000000 if os.name == "nt" else 0   # CREATE_NO_WINDOW: stops console windows flashing from child processes


def seed() -> None:
    """First run: copy starter skills and knowledge into the user's data folder. Never overwrites edits."""
    DATA.mkdir(parents=True, exist_ok=True)
    if DATA == BUNDLE:
        return
    for name in ("skills", "knowledge", "libraries"):
        src = BUNDLE / name
        if not src.is_dir():
            continue
        (DATA / name).mkdir(exist_ok=True)
        for item in src.iterdir():
            dst = DATA / name / item.name
            if not dst.exists():
                shutil.copytree(item, dst) if item.is_dir() else shutil.copy2(item, dst)
    if not (DATA / "mcp.json").exists():
        (DATA / "mcp.json").write_text('{"mcpServers": {}}', "utf-8")


seed()
