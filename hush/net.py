"""The only door to the internet.

Every outgoing request goes through open_url, which writes a line to a ledger the
user can read in Settings. Requests to this computer are not recorded.
"""
import json
from pathlib import Path
import threading
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from . import __version__

LOCAL = {"127.0.0.1", "localhost", "::1"}
_lock = threading.Lock()
_ledger = None


def use_ledger(path):
    global _ledger
    _ledger = Path(path)
    _ledger.parent.mkdir(parents=True, exist_ok=True)


def record(host, purpose):
    if _ledger is None:
        return
    line = json.dumps({"at": int(time.time()), "host": host, "purpose": purpose})
    with _lock, _ledger.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def history(limit=50):
    if _ledger is None or not _ledger.exists():
        return []
    rows = []
    for line in _ledger.read_text(encoding="utf-8").splitlines()[-limit:]:
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows[::-1]


def open_url(url, purpose, data=None, headers=None, timeout=30):
    parts = urlsplit(url)
    local = parts.hostname in LOCAL
    if parts.scheme != "https" and not (local and parts.scheme == "http"):
        raise ValueError("insecure_url")
    if not local:
        record(parts.hostname, purpose)
    return urlopen(Request(url, data, {"User-Agent": f"Hush/{__version__}", **(headers or {})}), timeout=timeout)
