"""Runs an open-weight model through a private llama.cpp server on this computer."""
import http.client
import json
import os
import secrets
import select
import socket
import subprocess
import sys
import threading
import time

from . import catalog

CONTEXT = 16384
# Some graphics drivers crash on newer Vulkan paths. Each step down is slower and safer, and the one that worked is remembered.
WAYS = {
    "gpu": (["-ngl", "auto"], {"GGML_VK_DISABLE_COOPMAT": "1", "GGML_VK_DISABLE_COOPMAT2": "1"}),
    "gpu-small": (["-ngl", "auto", "-ub", "128", "-fa", "off"], {"GGML_VK_DISABLE_COOPMAT": "1", "GGML_VK_DISABLE_COOPMAT2": "1"}),
    "cpu": (["-dev", "none", "-ngl", "0"], {}),
}
IDLE_SECONDS = 240


def _tie_to_parent(process):
    """Windows: the server dies with Hush, even if Hush crashes."""
    import ctypes
    from ctypes import wintypes as w

    class Basic(ctypes.Structure):
        _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("flags", w.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                    ("e", w.DWORD), ("f", ctypes.c_size_t), ("g", w.DWORD), ("h", w.DWORD)]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("mem", ctypes.c_size_t * 4)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = w.HANDLE
    k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    job = k.CreateJobObjectW(None, None)
    limits = Extended()
    limits.basic.flags = 0x2000
    k.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits))
    k.AssignProcessToJobObject(job, int(process._handle))
    return job


class Engine:
    def __init__(self):
        self.process = self.port = self.key = self.model_id = self.job = self.way = None
        self.lock = threading.RLock()
        self.wire = None          # the connection an answer is coming through
        self.closed = False
        self.busy = 0
        self.used = 0.0

    def running(self):
        return self.process is not None and self.process.poll() is None

    def _binary(self):
        name = "llama-server.exe" if sys.platform == "win32" else "llama-server"
        return next(catalog.folder(catalog.ENGINE.id).rglob(name), None)

    def start(self, model_id):
        with self.lock:
            if self.closed:
                raise catalog.Cancelled
            if self.running() and self.model_id == model_id:
                return
            binary = self._binary()
            if not binary or not catalog.installed(catalog.ENGINE.id) or not catalog.installed(model_id):
                raise ValueError("notes_model_missing")
            memory = catalog.folder(catalog.ENGINE.id) / "ways.json"
            try:
                known = json.loads(memory.read_text())
            except (OSError, ValueError):
                known = {}
            ways = list(WAYS)
            for way in ways[ways.index(known[model_id]) if known.get(model_id) in WAYS else 0:]:
                if self._launch(binary, model_id, way):
                    if known.get(model_id) != way:
                        memory.write_text(json.dumps(known | {model_id: way}))
                    self.way = way
                    return
                if self.closed:
                    raise catalog.Cancelled
            raise ValueError("engine_failed")

    def step_down(self):
        """The current way crashed mid-answer: never use it again for this model. True if another is left."""
        with self.lock:
            ways, model_id = list(WAYS), self.model_id
            self.stop()
            following = ways.index(self.way) + 1 if self.way else len(ways)
            if following >= len(ways):
                return False
            memory = catalog.folder(catalog.ENGINE.id) / "ways.json"
            known = json.loads(memory.read_text()) if memory.exists() else {}
            memory.write_text(json.dumps(known | {model_id: ways[following]}))
            return True

    def _launch(self, binary, model_id, way):
        self.stop()
        flags, extra = WAYS[way]
        weights = catalog.folder(model_id) / catalog.MODELS[model_id].files[0].name
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.key = secrets.token_urlsafe(24)
        command = [str(binary), "-m", str(weights), "--host", "127.0.0.1", "--port", str(self.port), "-c", str(CONTEXT),
                   "-np", "1", "--no-webui", "--reasoning", "off", *flags]
        with (catalog.folder(catalog.ENGINE.id) / "server.log").open("wb") as log:
            self.process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=binary.parent,
                                            env={**os.environ, **extra, "LLAMA_API_KEY": self.key},
                                            creationflags=0x08000000 if sys.platform == "win32" else 0)
        if sys.platform == "win32":
            self.job = _tie_to_parent(self.process)
        self.model_id = model_id
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline and self.running() and not self.closed:
            try:
                if self._request("GET", "/health", timeout=3)[0] == 200:
                    # A lost graphics device still reports healthy, so ask for one real word.
                    status, _ = self._request("POST", "/v1/chat/completions", {"messages": [{"role": "user", "content": "OK"}], "max_tokens": 2}, 60)
                    if status == 200:
                        self.used = time.monotonic()
                        return True
                    break
            except OSError:
                pass
            time.sleep(0.2)
        self.stop()
        return False

    def _connect(self, method, path, body, timeout, cancelled=lambda: False):
        link = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        link.connect()
        self.wire = link.sock
        link.request(method, path, json.dumps(body).encode() if body is not None else None,
                     {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        # While the model still reads a long transcript nothing arrives, but Stop has to work.
        end = time.monotonic() + timeout
        while not select.select([self.wire], [], [], 0.2)[0]:
            if cancelled() or time.monotonic() > end:
                link.close()
                raise catalog.Cancelled if cancelled() else TimeoutError
        return link, link.getresponse()

    def _request(self, method, path, body=None, timeout=60):
        link, response = self._connect(method, path, body, timeout)
        try:
            return response.status, response.read()
        finally:
            link.close()

    def tokens(self, model_id, text):
        self.start(model_id)
        status, body = self._request("POST", "/tokenize", {"content": text})
        return len(json.loads(body)["tokens"]) if status == 200 else len(text) // 3

    def chat(self, model_id, *args, **options):
        """Like _chat, but a crashed graphics driver costs time, not the answer."""
        cancelled = options.get("cancelled") or (args[3] if len(args) > 3 else lambda: False)
        while True:
            try:
                return self._chat(model_id, *args, **options)
            except ValueError as exc:
                if self.closed or cancelled():          # it was us who ended it, not the driver
                    raise catalog.Cancelled from None
                if str(exc) != "engine_failed" or not self.step_down():
                    raise

    def interrupt(self):
        """Stop was pressed: do not wait for the next word."""
        wire = self.wire
        if self.busy and wire:
            try:
                wire.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def _chat(self, model_id, messages, schema=None, on_text=None, cancelled=lambda: False, limit=2048, temperature=0.2):
        """Stream one answer. With a schema the output is guaranteed to be matching JSON unless it runs out of room."""
        with self.lock:
            self.start(model_id)
            self.busy += 1
        body = {"messages": messages, "stream": True, "max_tokens": limit, "temperature": temperature, "cache_prompt": True,
                "chat_template_kwargs": {"enable_thinking": False}}
        if schema:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}}
        try:
            link, response = self._connect("POST", "/v1/chat/completions", body, 3600, cancelled)          # a slow processor reads for minutes
            try:
                if response.status != 200:
                    detail = response.read().decode(errors="replace")
                    raise ValueError("too_long" if "context" in detail else "engine_failed")
                text = ""
                for raw in response:
                    if cancelled():
                        raise catalog.Cancelled
                    if not raw.startswith(b"data: ") or raw.startswith(b"data: [DONE]"):
                        continue
                    event = json.loads(raw[6:])
                    if event.get("error"):
                        raise ValueError("engine_failed")
                    for choice in event.get("choices") or []:
                        piece = choice.get("delta", {}).get("content") or ""
                        if piece:
                            text += piece
                            if on_text:
                                on_text(text)
                if cancelled():
                    raise catalog.Cancelled
                return text.strip()
            finally:
                link.close()
        except (OSError, http.client.HTTPException) as exc:
            raise ValueError("engine_failed") from exc
        finally:
            self.busy -= 1
            self.used = time.monotonic()

    def rest(self):
        """Give the memory back after a few idle minutes."""
        if self.running() and not self.busy and time.monotonic() - self.used > IDLE_SECONDS:
            self.stop()

    def close(self):
        """Hush ends. Does not wait for a model that is still loading."""
        self.closed = True
        process = self.process
        if process and process.poll() is None:
            process.terminate()
        self.stop()

    def stop(self):
        with self.lock:
            if self.running():
                self.process.terminate()
                try:
                    self.process.wait(5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
            self.process = self.model_id = None
            if self.job:
                import ctypes
                ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(self.job))
                self.job = None
