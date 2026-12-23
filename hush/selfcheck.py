"""Hush --check SOUND REPORT: exercise the real models inside a packaged build and write the result as JSON."""
import json
from pathlib import Path
import tempfile
import traceback


def run(sound, report):
    from . import ask, audio, catalog, export, library, notes, speech
    from .engine import Engine
    result, engine = {}, Engine()
    try:
        lib = library.Library(tempfile.mkdtemp())
        uid = lib.new("Check")
        result["seconds"] = audio.import_audio(sound, lib.folder(uid) / "import.wav")
        lib.set_segments(uid, speech.transcribe_meeting(lib.folder(uid), next(m for m in reversed(speech.available())), {"me": "Me", "them": "Them", "speaker": "Speaker"}))
        result["segments"] = lib.segments(uid)
        have = [m.id for m in catalog.of_kind("notes") if catalog.installed(m.id)]
        _, text, _ = notes.write(engine, have[0], result["segments"])
        lib.update(uid, notes=text)
        result["notes"] = text
        result["answer"] = ask.answer(engine, have[0], lib, "When is the launch?", uid)[0]
        export.docx(lib.root / "check.docx", lib.get(uid), result["segments"], {"my_notes": "", "transcript": "Transcript"})
        result["microphones"], result["speakers"] = len(audio.microphones()), len(audio.speakers())
        lib.close()
        result["ok"] = True
    except Exception:
        result["error"] = traceback.format_exc()
    finally:
        engine.stop()
    Path(report).write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return 0 if result.get("ok") else 1
