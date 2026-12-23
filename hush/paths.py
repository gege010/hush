"""Where Hush keeps things. HUSH_HOME moves everything, which tests rely on."""
import os
from pathlib import Path
import sys


def _base(windows, mac, linux):
    if sys.platform == "win32":
        return Path(os.environ.get(windows, Path.home()))
    if sys.platform == "darwin":
        return Path.home() / "Library" / mac
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / linux))


def library_dir():
    """Meetings and audio. The folder name predates version 2 so older libraries keep working."""
    if os.environ.get("HUSH_HOME"):
        return Path(os.environ["HUSH_HOME"]) / "library"
    return _base("APPDATA", "Application Support", ".local/share") / "Hush" / "Hush Studio"


def models_dir():
    """Large files that can always be downloaded again."""
    if os.environ.get("HUSH_MODELS"):
        return Path(os.environ["HUSH_MODELS"])
    if os.environ.get("HUSH_HOME"):
        return Path(os.environ["HUSH_HOME"]) / "models"
    return _base("LOCALAPPDATA", "Application Support", ".local/share") / "Hush" / "models"


def resource(*parts):
    return Path(__file__).resolve().parent.joinpath(*parts)


def assets(*parts):
    root = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
    return root.joinpath("assets", *parts)


def extension_dir():
    root = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
    return root / "extension"
