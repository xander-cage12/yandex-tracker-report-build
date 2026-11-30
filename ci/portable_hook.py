import os
import sys
from pathlib import Path

if sys.platform == "win32":
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="strict")

import tracker_core as core

base = Path(sys.executable).resolve().parent
if sys.platform == "darwin":
    bundle = next((p for p in Path(sys.executable).resolve().parents if p.suffix == ".app"), None)
    if bundle is not None:
        base = bundle.parent
if not os.access(base, os.W_OK):
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "YandexTrackerReport"
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support/YandexTrackerReport"
    else:
        # Linux: каталог данных пользователя по XDG Base Directory.
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local/share")) / "YandexTrackerReport"
core.SCRIPT_DIR = str(base)
core.LOG_DIR = str(base / "logs")
core.DEFAULT_CONFIG_DIR = str(base / "config")
core._POINTER_FILE = str(base / "config/config_location.txt")
