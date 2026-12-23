"""Run real transcription, speaker separation and live captions on one audio file.
Usage: python scripts/check_speech.py FILE [final|live] [MODEL]"""
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from hush import audio, speech

MODEL = sys.argv[3] if len(sys.argv) > 3 else "whisper-small"
folder = Path(tempfile.mkdtemp())
length = audio.import_audio(sys.argv[1], folder / "call.wav")
began = time.monotonic()
if sys.argv[2:3] == ["live"]:
    rows = []
    live = speech.Live(MODEL, lambda kind, row: rows.append(row), print)
    live.start()
    samples = (audio.decode(folder / "call.wav") * 32767).astype("<i2")
    for at in range(0, len(samples), 800):
        live.feed("call", at / audio.RATE, samples[at:at + 800])
    live.finish()
    live.join(100)
else:
    rows = speech.transcribe_meeting(folder, MODEL, {"me": "Me", "them": "Them", "speaker": "Speaker"})
took = time.monotonic() - began
print(f"{length:.0f}s of sound in {took:.1f}s ({length / took:.1f}x)")
for row in rows:
    print(f"{row['start']:6.1f} {row.get('speaker', '')} {row['text']}")
