"""The real window, driven through the backend, with the models replaced by fakes."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import wave

import numpy as np
from PySide6.QtCore import QMetaObject, QObject, QUrl, qInstallMessageHandler
import PySide6.QtQuick

from hush import audio, strings
from hush.app import build
from hush.library import parse_transcript
from sample import NOTES, TALK
from tests.test_ai import ANSWER, FakeEngine

problems = []
qInstallMessageHandler(lambda kind, context, message: problems.append(message) if "qml" in message.lower() or "TypeError" in message or "ReferenceError" in message else None)


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app, cls.qml, cls.hush = build(tempfile.mkdtemp(), background=False)
        cls.window = cls.qml.rootObjects()[0]
        cls.engine, cls.toasts = cls.hush.engine, []
        cls.hush.toast.connect(cls.toasts.append)
        cls.hush.set("ui_language", "id")
        for name, value in (("notes_model", "m"), ("speech_model", "s")):
            patch.object(cls.hush, name, lambda value=value: value).start()

    @classmethod
    def tearDownClass(cls):
        cls.hush.engine = cls.engine
        cls.hush.shutdown()
        patch.stopall()

    def wait(self, condition, limit=10):
        end = time.monotonic() + limit
        while time.monotonic() < end:
            self.app.processEvents()
            if condition():
                return
            time.sleep(0.01)
        self.fail("timed out")

    def idle(self):
        self.wait(lambda: not self.hush.job and self.hush.jobs.empty() and not self.hush._draft)
        for _ in range(5):
            self.app.processEvents()

    def test_import_notes_tasks_and_ask(self):
        source = Path(tempfile.mkdtemp()) / "Rapat.txt"
        source.write_text(TALK, encoding="utf-8")
        self.hush.engine = FakeEngine(ANSWER)
        self.hush.importFile(QUrl.fromLocalFile(str(source)))
        self.wait(lambda: self.hush.meeting.get("notes"))
        self.idle()
        self.assertEqual(self.window.property("page"), "meeting")
        self.assertEqual(self.hush.meeting["speakers"], ["Rani", "Dimas", "Sari"])
        self.assertEqual([t["text"] for t in self.hush.tasks if t["meeting"] == self.hush.meeting["id"]], ["Perbarui halaman harga", "Uji beban"])
        self.hush.checkTask(self.hush.meeting["id"], 1, True)
        self.assertIn("- [x] Uji beban", self.hush.meeting["notes"])
        self.hush.engine = FakeEngine("Rp29.000 [1].")
        self.hush.setScope("")
        self.hush.ask("Berapa harganya?")
        self.wait(lambda: self.hush.chat and not self.hush.chat[-1]["live"])
        self.assertIn("source:1", self.hush.chat[-1]["answer"])
        self.idle()

    def test_record_off_the_record_and_finish(self):
        def start(rec, mic, speaker):
            rec.began = time.monotonic() - 10
            rec.tracks[audio.MIC] = audio.Track(rec, audio.MIC, 16000, 1)
            rec.writer = __import__("threading").Thread(target=rec._drain, daemon=True)
            rec.writer.start()
        spoken = [{"start": 1.0, "end": 2.0, "speaker": "Saya", "text": "Setuju"}, {"start": 8.2, "end": 9.0, "speaker": "Saya", "text": "Rahasia"}]
        self.hush.engine = FakeEngine(ANSWER)
        with patch.object(audio.Recorder, "start", start), patch("hush.audio.microphones", return_value=[{"name": "M", "index": 1}]), \
                patch("hush.audio.default_microphone", lambda rows: rows[0]), patch("hush.audio.speakers", return_value=[]), \
                patch("hush.speech.live_model", return_value=None), patch("hush.speech.transcribe_meeting", return_value=spoken):
            self.hush.record("", "")
            self.assertTrue(self.hush.recording["on"], self.toasts)
            self.app.processEvents()
            self.assertEqual(self.window.property("page"), "record")
            uid = self.hush.recording["uid"]
            self.hush.setJottings(uid, "Ingat harga")
            self.hush.rec.quiet.append((8.0, 9.5))
            self.hush.finish(True)
            self.wait(lambda: self.hush.lib.get(uid)["notes"])
            self.idle()
        self.assertEqual([r["text"] for r in self.hush.lib.segments(uid)], ["Setuju"])
        self.assertEqual(self.hush.lib.get(uid)["title"], "Peluncuran Kebun")
        self.assertIn("Ingat harga", self.hush.engine.seen[0][1]["content"])
        self.assertAlmostEqual(self.hush.lib.get(uid)["duration"], 10, delta=1)

    def test_hush_a_part_of_a_finished_meeting(self):
        uid = self.hush.lib.new("Audio")
        wav = audio.WavFile(self.hush.lib.folder(uid) / "mic.wav")
        wav.write(np.full(16000 * 10, 4000, "<i2"))
        wav.close()
        self.hush.lib.update(uid, duration=10, notes=NOTES)
        self.hush.lib.set_segments(uid, [{"start": 2, "end": 4, "speaker": "A", "text": "gaji saya"}, {"start": 5, "end": 6, "speaker": "A", "text": "aman"}])
        self.hush.open(uid)
        self.assertEqual(len(self.hush.meeting["peaks"]), 600)
        self.hush.hushPart(2, 4)
        with wave.open(str(self.hush.lib.folder(uid) / "mic.wav")) as saved:
            data = np.frombuffer(saved.readframes(saved.getnframes()), "<i2")
        self.assertEqual((int(data[16000 * 3]), int(data[16000 * 5])), (0, 4000))
        self.assertEqual([s["text"] for s in self.hush.meeting["segments"]], ["aman"])
        self.assertTrue(self.hush.meeting["stale"])

    def test_own_styles_reach_the_model_and_can_be_removed(self):
        self.hush.saveTemplate("", "Singkat", "Only three bullets")
        key = self.hush.setting("template")
        self.assertEqual([t["name"] for t in self.hush.templates if t["own"]], ["Singkat"])
        uid = self.hush.lib.new("Gaya")
        self.hush.lib.set_segments(uid, [{"start": 0, "end": 1, "speaker": "A", "text": "Setuju"}])
        self.hush.engine = FakeEngine(ANSWER)
        self.hush.writeNotes(uid)
        self.wait(lambda: self.hush.lib.get(uid)["notes"])
        self.idle()
        self.assertIn("Style: Only three bullets", self.hush.engine.seen[0][0]["content"])
        self.hush.removeTemplate(key)
        self.assertEqual((self.hush.setting("template"), [t for t in self.hush.templates if t["own"]]), ("general", []))

    def test_transcribe_again_with_other_choices(self):
        uid = self.hush.lib.new("Ulang")
        self.hush.set("auto_notes", False)
        with patch("hush.speech.transcribe_meeting", return_value=[{"start": 0, "end": 1, "speaker": "A", "text": "Baru"}]) as run:
            self.hush.transcribeWith(uid, "whisper-turbo", "*", 3)
            self.wait(lambda: self.hush.lib.segments(uid))
            self.idle()
        self.hush.set("auto_notes", True)
        self.assertEqual((run.call_args.args[1], run.call_args.args[3], run.call_args.args[6]), ("whisper-turbo", "*", 3))
        self.assertEqual(len(self.hush.print(uid)), 40)
        self.assertEqual(self.hush.print("missing"), [])

    def test_languages_and_lookup(self):
        rows = self.hush.languages
        self.assertEqual((len(rows), rows[0]["id"], rows[1]["id"], rows[2]["id"]), (102, "", "*", "id"))
        self.assertTrue(all(r["name"] for r in rows))
        uid = self.hush.lib.new("Zebra unik")
        self.assertEqual([r["id"] for r in self.hush.lookup("zebra")], [uid])

    def test_looks_change_live(self):
        for key, value in (("room", "theatre"), ("line", "bars"), ("hue", "200"), ("size", "l"), ("slim", True), ("reader", "book")):
            self.hush.set(key, value)
            self.app.processEvents()
        self.assertEqual(self.hush.settings["room"], "theatre")
        for key, value in (("room", "library"), ("line", "silk"), ("hue", ""), ("size", "m"), ("slim", False), ("reader", "sans")):
            self.hush.set(key, value)

    def test_every_dialog_has_a_panel_around_its_words(self):
        self.hush.set("calm", True)          # no animation, so each dialog is fully open at once
        self.addCleanup(self.hush.set, "calm", False)
        self.window.setProperty("page", "settings")          # built when first opened
        self.app.processEvents()
        seen = 0
        for item in self.window.findChildren(QObject):
            if item.metaObject().className().startswith("Dialogue"):
                QMetaObject.invokeMethod(item, "open")
                self.app.processEvents()
                panel, words = item.property("background"), item.property("contentItem")
                self.assertGreater(panel.height(), words.height(), item.property("title"))
                self.assertGreater(words.height(), 60, item.property("title"))
                QMetaObject.invokeMethod(item, "close")
                seen += 1
        self.app.processEvents()
        self.assertGreaterEqual(seen, 9)
        self.assertEqual([p for p in problems if "undefined" in p], [])

    def test_notes_can_be_brought_back_and_a_correction_reaches_them(self):
        uid = self.hush.lib.new("Tinjauan husy")
        self.hush.lib.set_segments(uid, parse_transcript("[00:01] A · Kita pakai husy"))
        self.hush.open(uid)
        self.hush._save_notes(uid, "- [x] Pasang husy (A) [00:01]")
        self.hush._save_notes(uid, "- [ ] Pasang husy (A) [00:01]\n- Baru", rewritten=True)
        self.assertIn("- [x] Pasang", self.hush.meeting["notes"])
        self.assertTrue(self.hush.meeting["can_undo"])
        self.hush.undoNotes(uid)
        self.assertNotIn("Baru", self.hush.meeting["notes"])
        self.hush.replaceWord("husy", "Hush", True)
        self.assertEqual((self.hush.meeting["raw_title"], self.hush.meeting["segments"][0]["text"], self.hush.setting("vocabulary")), ("Tinjauan Hush", "Kita pakai Hush", "Hush"))
        self.assertEqual([t["text"] for t in self.hush.lib.tasks(uid)], ["Pasang Hush"])
        self.hush.set("vocabulary", "")
        self.hush.editSegment(self.hush.meeting["segments"][0]["id"], "Kita memakai Hush")
        self.assertTrue(self.hush.meeting["stale"])

    def test_old_recordings_go_but_words_stay(self):
        ids = [self.hush.lib.new("Lama"), self.hush.lib.new("Belum ditranskripsi"), self.hush.lib.new("Baru")]
        for uid in ids:
            wav = audio.WavFile(self.hush.lib.folder(uid) / "mic.wav")
            wav.close()
        for uid in (ids[0], ids[2]):
            self.hush.lib.set_segments(uid, parse_transcript("[00:01] A · Halo"))
        with self.hush.lib.db:
            self.hush.lib.db.execute("UPDATE meetings SET created='2020-01-01 00:00:00' WHERE id IN (?,?)", ids[:2])
        self.hush.set("audio_days", "30")
        self.assertEqual([len(audio.tracks(self.hush.lib.folder(u))) for u in ids], [0, 1, 1])
        self.assertEqual(len(self.hush.lib.segments(ids[0])), 1)
        self.hush.set("audio_days", "")

    def test_a_call_is_recorded_by_itself_only_when_asked(self):
        with patch("hush.detect.supported", return_value=True), patch("hush.detect.current_call", return_value="Zoom"), patch.object(self.hush, "record") as record:
            self.hush.seen_call = ""
            self.hush._watch()
            self.assertEqual((record.called, self.hush.prompt["kind"]), (False, "started"))
            self.hush.dismissPrompt()
            self.hush.set("auto_record", True)
            self.hush.seen_call = ""
            self.hush._watch()
            self.hush._watch()
            record.assert_called_once_with("", "Zoom")
        self.hush.set("auto_record", False)
        self.hush.seen_call = ""

    def test_window_place_is_kept_and_damage_is_ignored(self):
        self.hush.set("window", "not json")
        self.assertEqual(self.hush.kept_place(), {})
        self.hush.keepPlace('{"x": 5, "y": 6, "w": 1000, "h": 700, "full": false}', True)
        self.assertEqual((self.hush.kept_place()["x"], self.hush.kept_place()["w"]), (5, 1000))
        self.hush.set("window", "")

    def test_update_is_offered_and_waits_for_running_work(self):
        found = {"version": "99.0", "url": "https://github.com/x", "size": 5, "sha256": "aa"}
        with patch("hush.system.newest", return_value=found), patch("hush.system.installed", return_value=True):
            self.hush.checkUpdate(True)
            self.wait(lambda: self.hush.update["state"] == "found")
            self.assertEqual((self.hush.update["version"], self.hush.update["can"]), ("99.0", True))
            self.hush.job = object()
            with patch("hush.system.fetch") as fetch:
                self.hush.installUpdate()
                self.assertFalse(fetch.called)
            self.hush.job = None
            with patch("hush.system.fetch", side_effect=ValueError("checksum")), patch("hush.system.run_setup") as run:
                self.hush.installUpdate()
                self.wait(lambda: self.hush.update["state"] == "found")
                self.assertFalse(run.called)
        with patch("hush.system.newest", return_value={}):
            self.hush.checkUpdate(True)
            self.wait(lambda: self.hush.update["state"] == "")

    def test_failure_is_explained(self):
        uid = self.hush.lib.new("Kosong")
        self.hush.writeNotes(uid)
        self.wait(lambda: self.toasts and "dirangkum" in self.toasts[-1])
        self.idle()

    def test_export_from_the_window(self):
        uid = self.hush.lib.new("Ekspor")
        self.hush.lib.update(uid, notes=NOTES)
        self.hush.open(uid)
        folder = Path(tempfile.mkdtemp())
        for suffix in ("docx", "pdf", "md", "srt", "html"):
            self.hush.exportTo(QUrl.fromLocalFile(str(folder / f"a.{suffix}")))
            self.assertTrue((folder / f"a.{suffix}").exists(), suffix)

    def test_z_every_page_renders_without_qml_errors(self):
        for language in ("en", "id"):
            self.hush.set("ui_language", language)
            for look, room in (("dark", "observatory"), ("light", "gallery"), ("light", "library")):
                self.hush.set("appearance", look)
                self.hush.set("room", room)
                for page in ("home", "meetings", "tasks", "ask", "record", "settings", "setup", "meeting"):
                    self.window.setProperty("page", page)
                    for _ in range(3):
                        self.app.processEvents()
        self.assertEqual([p for p in problems if "propertyCache" not in p], [])

    def test_every_string_used_exists(self):
        import re
        root = Path(__file__).parent.parent / "hush"
        used = {k for p in (root / "qml").glob("*.qml") for k in re.findall(r"hush\.t\.(\w+)", p.read_text(encoding="utf-8"))}
        qml = "".join(p.read_text(encoding="utf-8") for p in (root / "qml").glob("*.qml"))
        rooms = json.loads(re.search(r"ROOMS = (\{.*\})", (root / "qml" / "rooms.js").read_text(encoding="utf-8"), re.S)[1])
        used |= {"room_" + r for r in rooms} | {f"line_{x}" for x in ("silk", "thread", "bars", "dots")} | {f"size_{x}" for x in "sml"} | set(re.findall(r'"(reader_\w+)"', qml))
        used |= {"reader_" + r for r in re.findall(r'\{ id: "(\w+)", face', qml)}
        used |= set(re.findall(r'_text\["(\w+)"\]', (root / "backend.py").read_text(encoding="utf-8")))
        self.assertEqual(used - set(strings.TEXT), set())
        for code in re.findall(r'ValueError\("(\w+)"\)', "".join(p.read_text(encoding="utf-8") for p in root.glob("*.py"))):
            if code not in ("insecure_url", "voices_invalid", "webhook_secret", "unknown"):
                self.assertIn("e_" + code, strings.TEXT)
