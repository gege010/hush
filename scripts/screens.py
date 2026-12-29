"""Render screens from sample data without touching the real library.
python scripts/screens.py OUT_FOLDER light|dark id|en PAGE..."""
import os
from pathlib import Path
import sys
import tempfile

root = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(root), str(root / "scripts")]
out, look, language, pages = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4:]
home = tempfile.mkdtemp()
import numpy as np
from hush import paths
os.environ.setdefault("HUSH_MODELS", str(paths.models_dir()))
os.environ["HUSH_HOME"] = home
from PySide6.QtCore import QMetaObject, QTimer, Q_ARG
import PySide6.QtQuick  # so the window is wrapped as a QQuickWindow
import traceback
sys.excepthook = lambda *e: (traceback.print_exception(*e), os._exit(1))
from hush import audio, library, notes
from hush.app import build
import sample
TALK, NOTES = (sample.TALK, sample.NOTES) if language == "id" else (sample.TALK_EN, sample.NOTES_EN)
NAME = "Peluncuran aplikasi Kebun" if language == "id" else "Kebun app launch"

out.mkdir(parents=True, exist_ok=True)
lib = library.Library(paths.library_dir())
for title, place, talk in (("Riset pengguna kota" if language == "id" else "City user research", "Zoom", 5), ("Ide kampanye musim hujan" if language == "id" else "Rainy season campaign", "", 3), ("Wawancara desainer" if language == "id" else "Designer interview", "Microsoft Teams", 2)):
    other = lib.new(title, place, folder="Marketing" if talk == 3 else "")
    part = [r | {"speaker": "ABCDE"[i % talk]} for i, r in enumerate(library.parse_transcript(TALK))][talk:]
    lib.set_segments(other, part)
    lib.update(other, duration=158)
uid = lib.new(NAME, "Google Meet", folder="Kebun")
rows = library.parse_transcript(TALK)
rows[-1]["end"] = 158
lib.set_segments(uid, rows)
lib.update(uid, notes=NOTES, duration=160, jottings="[01:20] Tanya Sari soal survei harga" if language == "id" else "[01:20] Ask Sari about the price survey")
lib.set_tasks(uid, notes.tasks_from(NOTES))
asked_, said = ("Kapan aplikasinya diluncurkan?", "Tanggal 15 Januari, dengan sinkronisasi offline sebagai versi beta [1].") if language == "id" else ("When does the app launch?", "On 15 January, with offline sync as a beta [1].")
more = ("Apa yang masih harus dikerjakan Dimas?", "Menjadwalkan uji beban ulang minggu depan [1]. Target angkanya belum diputuskan [2].") if language == "id" else ("What does Dimas still have to do?", "Plan another load test next week [1]. The number to aim for has not been decided [2].")
for scope in (uid, "*"):
    lib.remember(scope, asked_, said, '[{"meeting":"%s","start":58,"title":"%s","label":"00:58"}]' % (uid, NAME))
lib.remember("*", *more, '[{"meeting":"%s","start":131,"title":"%s","label":"02:11"},{"meeting":"%s","start":149,"title":"%s","label":"02:29"}]' % (uid, NAME, uid, NAME))
noise = np.random.default_rng(4)
wav = audio.WavFile(lib.folder(uid) / "mic.wav")
for second in range(160):
    loud = 0 if 97 < second < 101 else 0.05 + 0.4 * abs(np.sin(second * 0.7)) * noise.random()
    wav.write(noise.normal(0, loud * 9000, 16000).clip(-32000, 32000))
wav.close()
lib.db.execute("INSERT INTO quiet VALUES (?,?,?)", (uid, 97, 101))
lib.db.commit()
for name in ("Dimas", "Rani"):
    lib.know_voice(name, [1.0])
lib.update(uid, notes_before=NOTES)
lib.close()
if os.environ.get("PLAIN"):          # pictures for everyone do not name the devices of this computer
    audio.microphones = lambda *a: [{"index": 0, "name": "Microphone"}]
    audio.default_microphone = lambda mics: mics[0]
    audio.speakers = lambda *a: [{"index": 1, "name": "Headphones"}]
app, engine, hush = build(background=False)
hush.set("ui_language", language)
hush.set("appearance", look)
hush.set("setup_seen", True)
for pair in os.environ.get("LOOK", "").split():          # LOOK="room=theatre line=bars"
    hush.set(*pair.split("="))
window = engine.rootObjects()[0]
if os.environ.get("SIZE"):          # SIZE=940x540, the smallest window
    window.setGeometry(40, 40, *map(int, os.environ["SIZE"].split("x")))
steps = []
for page in pages:
    name, _, extra = page.partition(":")

    def show(name=name, extra=extra):
        if name == "meeting":
            hush.open(uid)
            from PySide6.QtQuick import QQuickItem
            view = next(i for i in window.findChildren(QQuickItem) if i.metaObject().className().startswith("MeetingView"))
            view.setProperty("panel", int(extra) if extra.isdigit() else 0)
            if extra == "find":
                QMetaObject.invokeMethod(view, "find", Q_ARG("QVariant", "harga"))
            view.setProperty("position", 60.0)
        elif name == "bin":          # bin is the list, bin:open one meeting in it
            for row in hush.lib.list()[1:3]:
                hush.remove(row["id"])
            QMetaObject.invokeMethod(window, "go", Q_ARG("QVariant", "meetings"), Q_ARG("QVariant", "::bin"))
            if extra:
                hush.open(hush.meetings[0]["id"])
        elif name == "dialog":          # dialog:fix_word opens the dialog with that title over the last page
            from PySide6.QtCore import QObject
            QMetaObject.invokeMethod(next(o for o in window.findChildren(QObject) if o.property("title") == hush.t[extra] and o.property("confirm")), "open")
        elif name == "record":
            from hush.audio import Recorder

            class Fake(Recorder):
                def level(self):
                    import math, time
                    return 0.12 * abs(math.sin(time.monotonic() * 2.2)) * abs(math.sin(time.monotonic() * 0.9)) + 0.004
                def stop(self): return 0
            import time
            hush.rec, hush.rec_uid = Fake(home), uid
            hush.rec.began = time.monotonic() - 754
            hush.live = object()
            hush.rec_lines = [r | {"clock": library.clock(r["start"]), "voice": ["Rani", "Dimas", "Sari"].index(r["speaker"])} for i, r in enumerate(rows[:6])]
            hush.ticker.start()
            hush.recordingChanged.emit(); hush.linesChanged.emit()
        else:
            if hush.rec:
                hush.rec = hush.live = None
                hush.recordingChanged.emit()
            if name == "command":
                from PySide6.QtQuick import QQuickItem
                from PySide6.QtCore import QObject
                return QMetaObject.invokeMethod(next(o for o in window.findChildren(QObject) if o.metaObject().className().startswith("Command")), "open")
            window.setProperty("page", name)
            if name == "home": view = next(i for i in window.findChildren(PySide6.QtQuick.QQuickItem) if i.metaObject().className().startswith("QuietLine") and i.width() > 700); QTimer.singleShot(250, lambda: [QMetaObject.invokeMethod(view, "pluck", Q_ARG("QVariant", x), Q_ARG("QVariant", p)) for x, p in ((340, .5), (620, -.5), (820, .4))])
            if name == "ask": hush.setScope("*")
            if name == "settings":
                from PySide6.QtQuick import QQuickItem
                next(i for i in window.findChildren(QQuickItem) if i.metaObject().className().startswith("SettingsView")).setProperty("tab", int(extra or 0))
                if os.environ.get("DOWN"):          # DOWN=1 shows the end of a long page
                    [f.setProperty("contentY", max(0, f.property("contentHeight") - f.height())) for f in window.findChildren(QQuickItem) if f.isVisible() and f.metaObject().className() == "QQuickFlickable" and f.width() > 600]

    def shoot(page=page):
        window.grabWindow().save(str(out / f"{page.replace(':', '-')}-{look}-{language}.png"))
    steps += [(show, 1700 if name == "record" else 900), (shoot, 50)]


def run():
    if not steps:
        hush.rec = None
        hush.shutdown()
        return app.exit()
    action, wait = steps.pop(0)
    action()
    QTimer.singleShot(wait, run)


QTimer.singleShot(600, run)
app.exec()
