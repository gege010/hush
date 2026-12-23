"""One whole meeting through the real app: record the speaker, live captions, off the record, transcript, notes, Ask.
Usage: python scripts/check_meeting.py FILE.wav   (temporary library, microphone off)"""
import os
from pathlib import Path
import sys
import tempfile
import time
import wave

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from hush import paths
os.environ["HUSH_MODELS"] = str(paths.models_dir())
os.environ["HUSH_HOME"] = tempfile.mkdtemp(prefix="hush-check-")
import numpy as np
import sounddevice as sd
from hush.app import build

app, engine, hush = build(background=False)
hush.toast.connect(lambda text: print("message:", text))


def spin(seconds=0, until=None):
    end = time.monotonic() + (seconds or 90)
    while time.monotonic() < end and not (until and until()):
        app.processEvents()
        time.sleep(0.01)


hush.set("mic", "-")          # "-" means not recorded; an empty value would pick the default
print("sources:", {k: v for k, v in hush.devices().items() if k in ("mic", "speaker")})
with wave.open(sys.argv[1]) as wav:
    rate, sound = wav.getframerate(), np.frombuffer(wav.readframes(wav.getframerate() * 27), "<i2")
hush.record("", "")
uid = hush.recording["uid"]
sd.play((sound * 0.25).astype("<i2"), rate)
spin(28)
print("clock", hush.recording.get("clock"), "live captions", hush.recording["live"], len(hush.live_rows) if hasattr(hush, "live_rows") else "")
assert not list(hush.lib.folder(uid).glob("mic*"))
began = time.monotonic()
hush.finish(True)
spin(until=lambda: hush.lib.get(uid)["notes"] and not hush.job)
print(f"notes ready {time.monotonic() - began:.1f}s after finishing")
row = hush.lib.get(uid)
print(row["title"], "|", row["transcript"], "|", row["notes"], sep="\n")
hush.setScope(uid)
hush.ask("When do we launch?")
spin(until=lambda: hush.chat and not hush.chat[-1]["live"])
print(hush.chat[-1]["answer"])
hush.shutdown()
