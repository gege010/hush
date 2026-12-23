"""Run the real local model on the sample meeting. Usage: python scripts/check_ai.py [model]"""
from pathlib import Path
import re
import sys
import tempfile
import time

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
sys.stdout.reconfigure(encoding="utf-8")
from hush import ask, library, notes
from hush.engine import Engine
from sample import TALK

model = sys.argv[1] if len(sys.argv) > 1 else "gemma-4-e2b"
engine, folder = Engine(), tempfile.mkdtemp()
lib = library.Library(folder)
uid = lib.new("Peluncuran Kebun")
lib.set_segments(uid, library.parse_transcript(TALK))
try:
    began = time.monotonic()
    engine.start(model)
    print(f"load {time.monotonic() - began:.1f}s")
    began, first = time.monotonic(), []
    data, text, language = notes.write(engine, model, lib.segments(uid), on_text=lambda t: first or first.append(time.monotonic() - began))
    print(f"notes {time.monotonic() - began:.1f}s, first words {first[0]:.1f}s, language {language}\n# {data['title']}\n{text}\n")
    lib.update(uid, notes=text)
    for question in ("Kapan aplikasinya diluncurkan dan siapa yang memperbaiki bug?", "Berapa anggaran pemasarannya?", "What price did they choose?"):
        began = time.monotonic()
        reply, sources = ask.answer(engine, model, lib, question, None if "price" in question else uid)
        print(f"? {question} ({time.monotonic() - began:.1f}s)\n{reply}\n  {[(s['title'], s['label']) for s in sources]}")
finally:
    engine.stop()
    lib.close()
