"""The real window, driven through the backend, with the models replaced by fakes."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import wave

import numpy as np
from PySide6.QtCore import Q_ARG, QMetaObject, QObject, QPoint, QPointF, Qt, QUrl, qInstallMessageHandler
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest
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

    def setUp(self):
        self.hush.set("calm", True)          # no animations to wait for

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
        self.assertEqual([s["text"] for s in self.hush.segments], ["aman"])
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
        self.assertEqual((self.hush.meeting["raw_title"], self.hush.segments[0]["text"], self.hush.setting("vocabulary")), ("Tinjauan Hush", "Kita pakai Hush", "Hush"))
        self.assertEqual([t["text"] for t in self.hush.lib.tasks(uid)], ["Pasang Hush"])
        self.hush.set("vocabulary", "")
        self.hush.editSegment(self.hush.segments[0]["id"], "Kita memakai Hush")
        self.assertTrue(self.hush.meeting["stale"])

    def test_old_recordings_go_but_words_stay(self):
        ids = [self.hush.lib.new("Lama"), self.hush.lib.new("Belum ditranskripsi"), self.hush.lib.new("Baru")]
        for uid in ids:
            wav = audio.WavFile(self.hush.lib.folder(uid) / "mic.wav")
            wav.close()
        for uid in ids[:2]:
            os.utime(self.hush.lib.folder(uid) / "mic.wav", (1.6e9, 1.6e9))
        for uid in (ids[0], ids[2]):
            self.hush.lib.set_segments(uid, parse_transcript("[00:01] A · Halo"))
        with self.hush.lib.db:
            self.hush.lib.db.execute("UPDATE meetings SET created='2020-01-01 00:00:00' WHERE id IN (?,?)", ids[:2])
        self.hush.set("audio_days", "30")
        self.assertEqual([len(audio.tracks(self.hush.lib.folder(u))) for u in ids], [0, 1, 1])
        self.assertEqual(len(self.hush.lib.segments(ids[0])), 1)
        # An old meeting that was imported, or recorded on, today keeps its new sound.
        audio.WavFile(self.hush.lib.folder(ids[0]) / "mic.wav").close()
        self.hush._drop_old_audio()
        self.assertEqual(len(audio.tracks(self.hush.lib.folder(ids[0]))), 1)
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

    def press(self, item, drift=0, x=None):
        spot = item.mapToScene(QPointF(item.width() / 2 if x is None else x, item.height() / 2)).toPoint()
        QTest.mousePress(self.window, Qt.LeftButton, Qt.NoModifier, spot)
        for step in range(1, 5):
            QTest.mouseMove(self.window, spot + QPoint(drift * step // 4, 0))
        QTest.mouseRelease(self.window, Qt.LeftButton, Qt.NoModifier, spot + QPoint(drift, 0))
        QTest.qWait(30)

    def items(self, kind):
        found, left = [], [self.window.contentItem()]
        while left:
            item = left.pop()
            left += item.childItems()
            if item.metaObject().className().startswith(kind):
                found.append(item)
        return found

    def test_one_press_changes_the_section_even_when_the_pointer_drifts(self):
        self.window.setProperty("page", "settings")
        QTest.qWait(400)
        view = self.items("SettingsView")[0]
        row = next(i for i in view.childItems() if i.metaObject().className().startswith("Tabs"))
        tabs = sorted((b for r in row.childItems() for b in r.childItems() if b.metaObject().className().startswith("QQuickAbstractButton")), key=lambda i: i.x())
        for drift in (0, 9, 18):
            for index in (1, 2, 3, 4, 5, 0):
                self.press(tabs[index], drift)
                self.assertEqual(view.property("tab"), index, f"drift {drift}")
        self.press(tabs[2], x=2)          # beside the word
        self.assertEqual(view.property("tab"), 2)
        self.assertTrue(all(abs(a.x() + a.width() - b.x()) < 1 for a, b in zip(tabs, tabs[1:])), "no dead space")
        view.setProperty("tab", 0)

    def point(self, item):
        return item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()

    def lit(self, item, name="Plate"):
        """The highlights that can be seen in a group."""
        QTest.qWait(60)
        return [i for i in item.childItems() if i.metaObject().className().startswith(name) and i.opacity() > 0.02]

    def test_search_opens_from_every_page_and_its_highlight_is_under_the_pointer(self):
        for name in ("Rapat satu", "Rapat dua", "Lainnya"):
            uid = self.hush.lib.new(name)
            self.hush.lib.set_segments(uid, parse_transcript("[00:01] A · Bicara soal lainnya"))
        bar = next(o for o in self.window.findChildren(QObject) if o.metaObject().className().startswith("Command"))
        self.window.requestActivate()          # the offscreen platform gives the keyboard to the recording pill
        for page in ("home", "meetings", "tasks", "ask", "settings"):
            QMetaObject.invokeMethod(self.window, "go", Q_ARG("QVariant", page), Q_ARG("QVariant", ""))
            QTest.qWait(250)
            seek = next(i for i in self.items("QQuickAbstractButton") if i.isVisible() and i.width() > 200 and self.point(i).y() < 44)
            turns = []
            count = lambda: turns.append(bar.property("visible"))
            bar.visibleChanged.connect(count)
            self.press(seek, 16)
            QTest.qWait(400)          # a panel that closes again at once can still be seen for a moment
            bar.visibleChanged.disconnect(count)
            self.assertEqual((bar.property("opened"), turns), (True, [True]), page)
            QTest.keyClick(self.window, Qt.Key_Escape)
            self.wait(lambda: not bar.property("visible"))
        for _ in range(2):          # a double click opens it as well, and the second half does not close it
            self.press(seek)
        QTest.qWait(self.app.styleHints().mouseDoubleClickInterval() + 200)
        self.assertTrue(bar.property("opened"), "double click")
        QTest.mouseClick(self.window, Qt.LeftButton, Qt.NoModifier, QPoint(20, 500))
        self.wait(lambda: not bar.property("visible"))
        self.press(seek)
        QTest.qWait(400)
        rows = next(i for i in self.items("QQuickListView") if i.isVisible() and i.width() > 500)
        spots = sorted((self.point(b) for d in rows.property("contentItem").childItems() for b in d.childItems() if b.metaObject().className().startswith("QQuickAbstractButton")), key=lambda p: p.y())
        QTest.mouseMove(self.window, spots[2])
        QTest.qWait(30)
        self.assertEqual(rows.property("currentIndex"), 0, "a pointer that was already there does not choose")
        for index in (1, 3, 2, 0):
            QTest.mouseMove(self.window, spots[index])
            QTest.qWait(30)
            self.assertEqual(rows.property("currentIndex"), index)
        QTest.keyClick(self.window, Qt.Key_Up)
        self.assertEqual(rows.property("currentIndex"), rows.property("count") - 1, "up from the first row goes to the last")
        QTest.keyClick(self.window, Qt.Key_Escape)
        self.wait(lambda: not bar.property("visible"))
        self.assertEqual(self.hush.lookup("lainnya")[0]["title"], "Lainnya")
        self.hush.set("calm", False)
        self.press(seek)
        self.wait(lambda: bar.property("visible"))
        for letter in "dua":
            QTest.keyClick(self.window, letter)          # typed while the bar still fades in
        QTest.qWait(300)
        QTest.keyClick(self.window, Qt.Key_Return)
        self.wait(lambda: self.window.property("page") == "meeting")
        self.assertEqual(self.hush.meeting["title"], "Rapat dua")

    def test_nothing_stays_lit_behind_the_pointer(self):
        QMetaObject.invokeMethod(self.window, "go", Q_ARG("QVariant", "home"), Q_ARG("QVariant", ""))
        QTest.qWait(100)
        rows = sorted((i for i in self.items("NavRow") if i.isVisible()), key=lambda i: self.point(i).y())
        side = rows[0].parentItem().parentItem()
        for row in rows:
            self.press(row)
            chosen = self.lit(side)
            self.assertEqual(len(chosen), 1, row.property("text"))
            self.assertAlmostEqual(chosen[0].mapToScene(QPointF(0, 0)).y(), row.mapToScene(QPointF(0, 0)).y(), delta=1)
        QTest.mouseMove(self.window, self.point(rows[1]))
        self.assertEqual(len(self.lit(side)), 2, "the chosen page and the one under the pointer")
        QTest.mouseMove(self.window, QPoint(700, 500))
        self.assertEqual(len(self.lit(side)), 1)
        view = self.items("SettingsView")[0]
        tabs = next(i for i in view.childItems() if i.metaObject().className().startswith("Tabs"))
        QTest.mouseMove(self.window, tabs.mapToScene(QPointF(120, 18)).toPoint())
        QTest.mouseMove(self.window, tabs.mapToScene(QPointF(300, 18)).toPoint())
        self.assertEqual(len(self.lit(tabs)), 1)
        self.press(next(i for i in rows if i.property("text") == "Beranda"))
        QMetaObject.invokeMethod(self.window, "go", Q_ARG("QVariant", "settings"), Q_ARG("QVariant", ""))
        self.assertEqual(self.lit(tabs), [], "a section left with a click is not lit on return")
        QTest.mouseMove(self.window, QPoint(700, 500))
        self.window.setProperty("page", "record")
        self.assertEqual(self.lit(side), [], "no page of the sidebar is lit while the recording is open")
        self.window.setProperty("page", "home")

    def test_a_row_with_a_switch_turns_it_and_a_new_section_starts_at_its_top(self):
        self.window.setProperty("page", "settings")
        view = self.items("SettingsView")[0]
        view.setProperty("tab", 2)
        QTest.qWait(300)
        row = next(i for i in self.items("SetRow") if i.isVisible() and i.property("text") == "Transkrip langsung")
        for expected in (False, True):
            self.press(row, x=40)
            self.assertIs(self.hush.setting("live"), expected)
        toggle = next(i for i in self.items("Toggle") if i.isVisible() and abs(self.point(i).y() - self.point(row).y()) < 4)
        self.press(toggle)
        self.assertIs(self.hush.setting("live"), False, "the switch itself turns once")
        self.press(toggle)
        scroll = next(i for i in view.childItems() if i.metaObject().className().startswith("QQuickFlickable"))
        scroll.setProperty("contentY", 120)
        view.setProperty("tab", 3)
        self.assertEqual(scroll.property("contentY"), 0)
        view.setProperty("tab", 0)

    def test_back_returns_to_where_you_came_from(self):
        one, two, gone = (self.hush.lib.new(name) for name in ("Pertama", "Kedua", "Dibuang"))
        with self.hush.lib.db:
            self.hush.lib.db.execute("UPDATE meetings SET created='2031-01-01 00:00:00' WHERE id=?", (one,))
        self.hush.changed.emit()
        win = self.window
        QMetaObject.invokeMethod(win, "go", Q_ARG("QVariant", "home"), Q_ARG("QVariant", ""))
        QTest.qWait(30)
        cover = next(i for i in self.items("Cover") if i.isVisible() and dict(i.property("m").toVariant() if hasattr(i.property("m"), "toVariant") else i.property("m"))["id"] == one)
        self.press(cover, 14)
        self.assertEqual((win.property("page"), self.hush.meeting["id"], win.property("behindName")), ("meeting", one, "Beranda"))
        self.hush.open(two)
        QTest.qWait(30)
        self.hush.open(gone)
        QTest.qWait(30)
        self.hush.remove(gone)
        QTest.qWait(60)
        QMetaObject.invokeMethod(win, "go", Q_ARG("QVariant", "tasks"), Q_ARG("QVariant", ""))
        QTest.qWait(30)
        seen = []
        while win.property("behindName") and len(seen) < 5:
            QTest.keyClick(win, Qt.Key_BracketLeft, Qt.ControlModifier) if sys.platform == "darwin" else QTest.keyClick(win, Qt.Key_Left, Qt.AltModifier)
            QTest.qWait(40)
            seen.append(self.hush.meeting["title"] if win.property("page") == "meeting" else win.property("page"))
            if seen[-1] == "home":
                break
        self.assertEqual(seen, ["meetings", "Kedua", "Pertama", "home"])
        back, onward = (next(i for i in self.items("Btn") if i.objectName() == name) for name in ("back", "next"))
        seen = []
        while onward.isEnabled() and len(seen) < 6:
            self.press(onward)
            QTest.qWait(40)
            seen.append(self.hush.meeting["title"] if win.property("page") == "meeting" else win.property("page"))
        self.assertEqual(seen, ["Pertama", "Kedua", "meetings", "tasks"])
        self.press(back)
        QTest.qWait(40)
        self.assertTrue(onward.isEnabled())
        QMetaObject.invokeMethod(win, "go", Q_ARG("QVariant", "settings"), Q_ARG("QVariant", ""))
        QTest.qWait(40)
        self.assertFalse(onward.isEnabled(), "a new page starts a new way forward")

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
