"""Explicitly paired, loopback-only receiver for visible meeting participant names."""
import hmac
import json
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from .meetings import platform_of


def meeting_room(url):
    platform = platform_of(url)
    path = urlsplit(url).path
    if platform == "Google Meet":
        match = re.fullmatch(r"/([a-z]{3}-[a-z]{4}-[a-z]{3})/?", path)
    elif platform == "Zoom":
        match = re.search(r"/(?:j/|wc/(?:join/)?)(\d{9,11})(?:/|$)", path)
    else:
        match = None
    if not match:
        raise ValueError("bad_room")
    return platform, match[1]


class RosterBridge:
    def __init__(self, room, receive):
        token = secrets.token_urlsafe(24)
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_POST(self):
                if self.path != "/participants" or not hmac.compare_digest(
                    self.headers.get("Authorization","").encode(), ("Bearer "+token).encode()
                ):
                    return self.send_error(403)
                try:
                    length=int(self.headers.get("Content-Length","0"))
                    if not 0 < length <= 65536:return self.send_error(413)
                    body=json.loads(self.rfile.read(length))
                    if meeting_room(body["url"]) != room:return self.send_error(409)
                    names=body["names"]
                    if not isinstance(names,list) or len(names)>500 or any(not isinstance(n,str) for n in names):
                        raise ValueError
                    names=list(dict.fromkeys(" ".join(n.split())[:160] for n in names if n.strip()))
                except (ValueError,KeyError,TypeError):
                    return self.send_error(400)
                receive(names)
                self.send_response(204);self.end_headers()
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.code=f"{self.server.server_port}.{token}"
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={"poll_interval":.05},daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
