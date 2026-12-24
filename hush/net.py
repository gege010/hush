"""The only door to the internet.

Every outgoing request goes through open_url, which writes a line to a ledger the
user can read in Settings. So does every address a server sends us on to. Requests
to this computer are not recorded.
"""
import json
from pathlib import Path
import threading
import time
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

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


def _admit(url, purpose, local_too=True):
    parts = urlsplit(url)
    local = parts.hostname in LOCAL
    if parts.scheme != "https" and not (local and parts.scheme == "http") or (local and not local_too):
        raise ValueError("insecure_url")
    if not local:
        record(parts.hostname, purpose)


class _Redirects(HTTPRedirectHandler):
    def __init__(self, purpose, local):
        self.purpose, self.local = purpose, local

    def redirect_request(self, request, response, code, message, headers, url):
        _admit(url, self.purpose, self.local)          # a stranger may not point us at this computer
        return super().redirect_request(request, response, code, message, headers, url)


def open_url(url, purpose, data=None, headers=None, timeout=30):
    _admit(url, purpose)
    door = build_opener(_Redirects(purpose, urlsplit(url).hostname in LOCAL))
    return door.open(Request(url, data, {"User-Agent": f"Hush/{__version__}", **(headers or {})}), timeout=timeout)
