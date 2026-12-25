"""What makes Hush a resident of the computer: starting with Windows, updating itself, one running copy, a log."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from urllib.error import HTTPError

from . import __version__, net, paths

RELEASES = "https://api.github.com/repos/gege010/hush/releases/latest"
PAGE = "https://github.com/gege010/hush/releases/latest"
SETUP = "Hush-Setup.exe"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


# One running copy -------------------------------------------------------------

def door_name():
    return "hush-" + hashlib.sha256(str(paths.library_dir()).encode()).hexdigest()[:16]


def knock(word=b"show"):
    """Ask the copy that is already running to show itself or to quit. Returns its answer, or None when there is none."""
    from PySide6.QtNetwork import QLocalSocket
    socket = QLocalSocket()
    socket.connectToServer(door_name())
    if not socket.waitForConnected(300):
        return None
    socket.write(word)
    socket.waitForBytesWritten(500)
    socket.waitForReadyRead(2000)
    answer = bytes(socket.readAll().data())
    socket.close()
    return answer


def open_door(answer):
    """answer(word) runs in the first copy and returns bytes."""
    from PySide6.QtNetwork import QLocalServer
    door = QLocalServer()
    QLocalServer.removeServer(door_name())          # left behind by a crash on macOS and Linux
    door.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)

    def visitor():
        guest = door.nextPendingConnection()

        def hear():
            guest.write(answer(bytes(guest.readAll().data())))
            guest.flush()
        guest.readyRead.connect(hear)
        guest.disconnected.connect(guest.deleteLater)
    door.newConnection.connect(visitor)
    door.listen(door_name())
    return door


def quit_running():
    """Used by the installer. 0: nothing is running any more. 2: a recording is under way, so Hush stays."""
    answer = knock(b"quit")
    if answer == b"recording":
        return 2
    for _ in range(80):
        if answer is None:
            return 0
        time.sleep(0.25)
        answer = knock(b"alive")
    return 1


# Starting with Windows ----------------------------------------------------------

def installed():
    """True when the installer put Hush here, so the installer can also update it."""
    return sys.platform == "win32" and getattr(sys, "frozen", False) and (Path(sys.executable).parent / "unins000.exe").exists()


def can_autostart():
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def autostart(on=None):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        if on:
            winreg.SetValueEx(key, "Hush", 0, winreg.REG_SZ, f'"{sys.executable}" --quiet')
        elif on is False:
            try:
                winreg.DeleteValue(key, "Hush")
            except FileNotFoundError:
                pass
        try:
            return Path(sys.executable).name.lower() in winreg.QueryValueEx(key, "Hush")[0].lower()
        except FileNotFoundError:
            return False


# While work is under way --------------------------------------------------------------

_awake = None


def stay_awake(on):
    """Keep the computer from falling asleep by itself. The screen may still turn off. Call from the main thread."""
    global _awake
    if on == bool(_awake):
        return
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x1 if on else 0))
        _awake = on
    elif on:
        command = ["caffeinate", "-i", "-w", str(os.getpid())] if sys.platform == "darwin" else ["systemd-inhibit", "--what=idle", "--who=Hush", "--why=Recording", "sleep", "infinity"]
        try:
            _awake = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:          # no systemd: nothing to ask
            _awake = None
    else:
        _awake.terminate()
        _awake.wait(3)
        _awake = None


def can_hide():
    return sys.platform == "win32" and sys.getwindowsversion().build >= 19041


def hide_from_screens(windows, on):
    """Leave Hush out of screen shares, recordings and screenshots, while the user still sees it."""
    if not can_hide():
        return
    import ctypes
    from ctypes import wintypes
    for window in windows:
        ctypes.windll.user32.SetWindowDisplayAffinity(wintypes.HWND(int(window.winId())), 0x11 if on else 0)


# Links -----------------------------------------------------------------------------------

def can_link():
    """hush:// links work when an installer registered them."""
    return bool(getattr(sys, "frozen", False)) and sys.platform != "darwin"


def linked(address):
    """The meeting a hush://meeting/<id> link points at, or ''. A link can only open something, never start it."""
    found = re.fullmatch(r"hush://meeting/([\w-]{1,64})/?", address.strip())
    return found[1] if found else ""


# Updates --------------------------------------------------------------------------

def _number(version):
    return tuple(int(n) for n in re.findall(r"\d+", version)[:3])


def newest():
    """{} when up to date, else version, url, size and sha256 of the installer. Raises when GitHub cannot be reached."""
    try:
        with net.open_url(RELEASES, "update") as response:
            release = json.loads(response.read(2_000_000))
    except HTTPError as exc:
        if exc.code == 404:          # nothing published yet
            return {}
        raise
    version = release.get("tag_name", "").lstrip("v")
    if not version or _number(version) <= _number(__version__):
        return {}
    setup = next((a for a in release.get("assets", []) if a["name"] == SETUP), {})
    digest = setup.get("digest") or ""
    return {"version": version, "url": setup.get("browser_download_url", ""), "size": setup.get("size", 0), "sha256": digest.removeprefix("sha256:")}


def fetch(update, report, cancelled=lambda: False):
    """Download the installer and check it against the fingerprint GitHub publishes. Returns its path."""
    target, digest, have = Path(tempfile.mkdtemp(prefix="hush-update-")) / SETUP, hashlib.sha256(), 0
    with net.open_url(update["url"], "update_download", timeout=60) as response, target.open("wb") as handle:
        while block := response.read(1 << 18):
            if cancelled():
                raise InterruptedError
            handle.write(block)
            digest.update(block)
            have += len(block)
            report(have / update["size"] if update["size"] else 0)
    if not update["sha256"] or digest.hexdigest() != update["sha256"]:
        target.unlink()
        raise ValueError("checksum")
    return target


def run_setup(path):
    """The installer waits for Hush to close, replaces it and opens it again."""
    subprocess.Popen([str(path), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/REOPEN=1"], close_fds=True, creationflags=0x00000008 | 0x00000200)


# Log --------------------------------------------------------------------------------

def log_path():
    return paths.library_dir() / "hush.log"


def keep_log():
    """Problems go to a small file that only the user can see. It never holds meeting content on purpose."""
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 400_000:
        path.write_text(path.read_text(encoding="utf-8", errors="replace")[-100_000:], encoding="utf-8")
    lock = threading.Lock()

    def note(text):
        with lock, path.open("a", encoding="utf-8") as handle:
            handle.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {__version__} {text.rstrip()}\n")

    def hook(kind, exc, trace, *_):
        note("".join(traceback.format_exception(kind, exc, trace)))
    sys.excepthook = hook
    threading.excepthook = lambda a: hook(a.exc_type, a.exc_value, a.exc_traceback)
    from PySide6.QtCore import QtMsgType, qInstallMessageHandler
    qInstallMessageHandler(lambda level, context, message: note(message) if level in (QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg) or (".qml" in message and "setGeometry" not in message) else None)
    import faulthandler
    faulthandler.enable(path.open("a", encoding="utf-8"))
