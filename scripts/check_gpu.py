"""Try one way of running the engine: python scripts/check_gpu.py LABEL [ENV=VALUE ...] -- [server flags]"""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hush import catalog
from hush.engine import Engine, _tie_to_parent
label, rest = sys.argv[1], sys.argv[2:]
cut = rest.index("--")
env = dict(v.split("=", 1) for v in rest[:cut])
model = catalog.folder("gemma-4-e2b") / catalog.MODELS["gemma-4-e2b"].files[0].name
log = open(Path(os.environ["TEMP"]) / "hush-gpu.log", "wb")
p = subprocess.Popen([str(Engine()._binary()), "-m", str(model), "--port", "18099", "-c", "16384", "-np", "1", "--no-webui", "--reasoning", "off", *rest[cut + 1:]],
                     stdout=log, stderr=log, env={**os.environ, **env}, creationflags=0x08000000)
job = _tie_to_parent(p)
t = time.monotonic()
try:
    while time.monotonic() - t < 40 and p.poll() is None:
        try:
            urllib.request.urlopen("http://127.0.0.1:18099/health", timeout=2); break
        except OSError: time.sleep(.3)
    load = time.monotonic() - t
    body = {"messages": [{"role": "user", "content": "Tulis tiga kalimat tentang rapat yang tenang. " + "Konteks rapat panjang. " * 250}], "max_tokens": 120}
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18099/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=60))
        s = r["timings"]
        print(f"{label}: OK load {load:.1f}s, prompt {s['prompt_per_second']:.0f} tok/s, write {s['predicted_per_second']:.0f} tok/s")
    except Exception as e:
        print(f"{label}: FAILED load {load:.1f}s {type(e).__name__}")
finally:
    p.kill()
