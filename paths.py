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


def _copy_missing_tree(source: Path, destination: Path) -> None:
    """Add newly shipped defaults recursively without overwriting user edits."""
    if source.is_dir():
        if destination.exists() and (not destination.is_dir() or destination.is_symlink()):
            return
        destination.mkdir(parents=True, exist_ok=True)
        for child in source.iterdir():
            _copy_missing_tree(child, destination / child.name)
    elif not destination.exists() and not destination.is_symlink():
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def seed() -> None:
    """Seed defaults and additive library updates without overwriting user content."""
    DATA.mkdir(parents=True, exist_ok=True)
    if DATA == BUNDLE:
        return
    for name in ("skills", "knowledge", "libraries"):
        src = BUNDLE / name
        if src.is_dir():
            _copy_missing_tree(src, DATA / name)
    if not (DATA / "mcp.json").exists():
        (DATA / "mcp.json").write_text('{"mcpServers": {}}', "utf-8")


seed()
