"""Notice when a call app starts or stops using the microphone (Windows and Linux)."""
from pathlib import Path
import re
import shutil
import sys

from .audio import pulse

NATIVE = {"zoom": "Zoom", "ms-teams": "Microsoft Teams", "msteams": "Microsoft Teams", "teams": "Microsoft Teams", "webex": "Webex",
          "ciscocollabhost": "Webex", "slack": "Slack", "discord": "Discord", "whatsapp": "WhatsApp", "telegram": "Telegram",
          "zoom.real": "Zoom", "teams-for-linux": "Microsoft Teams", "telegram-desktop": "Telegram"}
BROWSERS = {"chrome", "msedge", "firefox", "brave", "opera", "vivaldi", "arc"}
TITLES = ((re.compile(r"^Meet\s*[-–:]|meet\.google\.com|Google Meet", re.I), "Google Meet"), (re.compile(r"zoom", re.I), "Zoom"),
          (re.compile(r"microsoft teams|teams\.", re.I), "Microsoft Teams"), (re.compile(r"webex", re.I), "Webex"))


def supported():
    return sys.platform == "win32" or bool(shutil.which("pactl"))


def apps_using_microphone():
    """Names of the programs that are listening right now."""
    if sys.platform != "win32":
        about = [r.get("properties", {}) for r in pulse("list", "source-outputs") or []]
        # Recording a monitor is not a microphone, and Hush itself does not count.
        return [Path(p.get("application.process.binary") or p.get("application.name", "")).name for p in about if p.get("application.name") != "Hush"]
    import winreg
    base = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"
    found = []

    def scan(path, packaged):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                for i in range(winreg.QueryInfoKey(key)[0]):
                    name = winreg.EnumKey(key, i)
                    if name == "NonPackaged":
                        continue
                    try:
                        with winreg.OpenKey(key, name) as app:
                            if winreg.QueryValueEx(app, "LastUsedTimeStop")[0] == 0:
                                found.append(name.split("_")[0] if packaged else name.split("#")[-1])
                    except OSError:
                        continue
        except OSError:
            pass
    scan(base, True)
    scan(base + r"\NonPackaged", False)
    return found


def window_titles():
    if sys.platform != "win32":
        return []
    import ctypes
    from ctypes import wintypes as w
    user, titles = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, w.HWND, w.LPARAM)
    def visit(handle, _):
        if user.IsWindowVisible(handle) and (size := user.GetWindowTextLengthW(handle)):
            text = ctypes.create_unicode_buffer(size + 1)
            user.GetWindowTextW(handle, text, size + 1)
            titles.append(text.value)
        return True
    user.EnumWindows(visit, 0)
    return titles


def current_call(apps=None, titles=None):
    """Platform name of the call in progress, or ''."""
    apps = apps_using_microphone() if apps is None else apps
    browser = False
    for app in apps:
        name = app.lower().removesuffix(".exe")
        for key, platform in NATIVE.items():
            if name == key or name.split(".")[-1] == key:
                return platform
        browser = browser or name in BROWSERS
    if browser:
        for title in window_titles() if titles is None else titles:
            for pattern, platform in TITLES:
                if pattern.search(title):
                    return platform
    return ""
