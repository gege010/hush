"""The window again: the bin, finding words, recording on, copies and backups. Apart from test_app so both run at once."""
from datetime import datetime
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import zipfile

import numpy as np
from PySide6.QtCore import QMetaObject, QObject, QPointF, Qt, QUrl, Q_ARG
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlExpression, qmlContext
from PySide6.QtTest import QTest
import PySide6.QtQuick

from hush import audio, dictate, keep, speech, system
from hush.library import Library, parse_transcript
from sample import NOTES, TALK
from tests import test_app
from tests.test_ai import ANSWER, FakeEngine


class MoreTests(unittest.TestCase):
    setUpClass, tearDownClass, setUp = classmethod(test_app.AppTests.setUpClass.__func__), classmethod(test_app.AppTests.tearDownClass.__func__), test_app.AppTests.setUp
    wait, idle, press, items, point = (getattr(test_app.AppTests, name) for name in ("wait", "idle", "press", "items", "point"))

    def meeting(self, title="Rapat", talk=TALK, **fields):
        uid = self.hush.lib.new(title)
        self.hush.lib.set_segments(uid, parse_transcript(talk))
        self.hush.lib.update(uid, **{"duration": 160.0, **fields})
        self.hush.changed.emit()
        return uid

    def sound(self, uid, name="mic", seconds=10, value=4000):
        wav = audio.WavFile(self.hush.lib.folder(uid) / f"{name}.wav")
        wav.write(np.full(16000 * seconds, value, "<i2"))
        wav.close()

    def go(self, page, folder=""):
        QMetaObject.invokeMethod(self.window, "go", Q_ARG("QVariant", page), Q_ARG("QVariant", folder))
        QTest.qWait(60)

    def test_a_deleted_meeting_can_come_back_and_leaves_for_good_after_thirty_days(self):
        uid = self.meeting("Salah hapus", notes=NOTES)
        self.hush.lib.set_tasks(uid, [{"text": "Tugas unik"}])
        self.hush.changed.emit()
        self.hush.open(uid)
        self.hush.remove(uid)
        QTest.qWait(60)
        self.assertEqual((self.hush.meeting, self.hush.binned, [t for t in self.hush.tasks if t["text"] == "Tugas unik"], self.hush.lookup("salah")), ({}, 1, [], []))
        undo = next(b for b in self.items("Btn") if b.isVisible() and b.property("text") == "Urungkan")
        self.press(undo)
        self.assertEqual((self.hush.binned, [r["id"] for r in self.hush.lookup("salah")]), (0, [uid]))
        self.hush.remove(uid)
        self.go("meetings", "::bin")
        self.assertEqual([m["id"] for m in self.hush.meetings], [uid])
        self.assertEqual(self.hush._shelf, "")
        self.hush.open(uid)
        QTest.qWait(60)
        self.press(next(b for b in self.items("Btn") if b.isVisible() and b.property("text") == "Pulihkan"))
        self.assertFalse(self.hush.meeting["binned"])
        self.hush.remove(uid)
        with patch.object(self.hush, "checkUpdate"):
            self.hush._daily()
            self.assertTrue(self.hush.lib.get(uid))
            self.hush.lib.update(uid, binned="2020-01-01 00:00:00")
            self.hush._daily()
        self.assertIsNone(self.hush.lib.get(uid))
        self.assertFalse(self.hush.lib.folder(uid).exists())

    def test_the_window_never_shows_the_state_before(self):
        view, win = self.items("MeetingView")[0], self.window
        for title in ("Pertama", "Kedua"):
            uid = self.meeting(title, f"[00:01] A · Isi {title}", notes=f"Catatan {title}")
            self.assertEqual(self.hush.meetings[0]["title"], title)
            self.hush.open(uid)
            m = view.property("m")
            self.assertEqual((m["title"], m["notes"], view.property("segs")[0]["text"]), (title, f"Catatan {title}", f"Isi {title}"))
        rows = self.items("MeetingsView")[0]
        self.hush.setTitle(uid, "Ketiga")
        self.assertEqual((view.property("m")["title"], rows.property("rows")[0]["title"]), ("Ketiga", "Ketiga"))
        self.hush.setJottings(uid, "Baru")
        self.assertEqual(view.property("m")["jottings"], "Baru")

    def test_words_are_found_in_a_transcript(self):
        self.hush.set("fluent", False)
        uid = self.meeting("Panjang", "\n".join(f"[{i // 60:02}:{i % 60:02}] A · " + ("Harga <baru> naik" if i % 50 == 10 else "Hal lain") for i in range(300)))
        self.hush.open(uid)
        self.go("meeting") if self.window.property("page") != "meeting" else None
        view = self.items("MeetingView")[0]
        self.window.requestActivate()
        QTest.keyClick(self.window, Qt.Key_F, Qt.ControlModifier)
        for letter in "harga <":
            QTest.keyClick(self.window, letter)
        self.assertEqual([int(i) for i in view.property("hits").toVariant()], [10, 60, 110, 160, 210, 260])
        lines = next(i for i in self.items("QQuickListView") if i.isVisible() and i.property("count") == 300)
        QTest.keyClick(self.window, Qt.Key_Return)
        QTest.keyClick(self.window, Qt.Key_Return)
        QTest.qWait(40)
        self.assertEqual(view.property("hit"), 2)
        # Heights of lines not drawn yet are guesses, so compare the line at the top, not the pixel.
        top = QQmlExpression(qmlContext(lines), lines, "indexAt(20, contentY + 4)")
        first = top.evaluate()[0]
        self.assertTrue(80 < first <= 110, first)
        # Correcting a line far down keeps the place.
        self.hush.editSegment(self.hush.segments[110]["id"], "Harga <baru> turun")
        QTest.qWait(40)
        self.assertEqual(top.evaluate()[0], first)
        QTest.keyClick(self.window, Qt.Key_Escape)
        self.assertFalse(view.property("finding"))
        other = self.meeting("Lain")
        self.hush.open(other)
        QTest.qWait(40)
        self.assertLess(lines.property("contentY"), 10, "another meeting starts at its top")
        self.hush.set("fluent", True)

    def test_the_transcript_reads_clean_but_keeps_the_words(self):
        uid = self.meeting("Bersih", "[00:01] A · Um, jadi jadi kita bisa rilis itu untuk semua\n[00:05] A · Dan itu akan kita bahas dengan tim yang ada")
        self.hush.open(uid)
        self.assertEqual((self.hush.segments[0]["text"], self.hush.segments[0]["raw"]), ("Jadi kita bisa rilis itu untuk semua", "Um, jadi jadi kita bisa rilis itu untuk semua"))
        self.hush.copyMeeting(True)
        self.assertIn("· Jadi kita bisa", QGuiApplication.clipboard().text())
        self.hush.set("fluent", False)
        self.assertIn("Um, jadi", self.hush.segments[0]["text"])
        self.hush.set("fluent", True)

    def test_own_notes_date_and_one_speaker_can_be_changed_later(self):
        uid = self.meeting("Nanti", notes=NOTES)
        self.hush.open(uid)
        self.hush.setJottings(uid, "Ingat anggaran")
        self.assertEqual((self.hush.meeting["jottings"], self.hush.meeting["stale"]), ("Ingat anggaran", True))
        self.hush.setDate(uid, "2025-03-04 09:30")
        self.assertEqual((self.hush.meeting["created"], self.hush.meeting["day"]), ("2025-03-04 09:30", "4 Mar 2025"))
        self.hush.setDate(uid, "2025-13-04 09:30")
        self.assertIn("2026-12-24", self.toasts[-1])
        self.hush.setSpeaker(self.hush.segments[1]["id"], "Budi")
        self.assertEqual([s["speaker"] for s in self.hush.segments[:4]], ["Rani", "Budi", "Rani", "Dimas"])
        self.hush.copyMeeting(False)
        data = QGuiApplication.clipboard().mimeData()
        self.assertTrue(data.text().startswith("# Nanti\n\n04/03/2025 09:30  Rani, Budi"), data.text()[:80])
        self.assertIn("<h1>Nanti</h1>", data.html())
        self.assertNotIn("<style>", data.html().split("</head>")[-1])

    def test_a_finished_meeting_goes_on_without_losing_what_was_corrected(self):
        uid = self.meeting("Bersambung", "[00:01] Saya · Sudah diperbaiki", duration=10.0, notes="- [x] Kirim draf (Saya) [00:01]")
        self.sound(uid)
        self.hush.open(uid)

        def start(rec, mic, speaker):
            rec.began = time.monotonic() - rec.first - 5
            rec.tracks[audio.MIC] = audio.Track(rec, audio.MIC, 16000, 1)
            rec.writer = threading.Thread(target=rec._drain, daemon=True)
            rec.writer.start()
        self.hush.engine = FakeEngine(ANSWER)
        with patch.object(audio.Recorder, "start", start), patch("hush.audio.microphones", return_value=[{"name": "M", "index": 1}]), patch("hush.audio.default_microphone", lambda rows: rows[0]), \
                patch("hush.audio.speakers", return_value=[]), patch("hush.speech.live_model", return_value=None), patch("hush.detect.current_call", return_value=""), \
                patch("hush.speech.transcribe_meeting", return_value=[{"start": 12.0, "end": 13.0, "speaker": "Saya", "text": "Tambahan"}]) as run:
            self.hush.goOn(uid)
            self.assertEqual((self.hush.recording["uid"], self.hush.lib.get(uid)["since"]), (uid, 10))
            self.assertGreaterEqual(self.hush.rec.clock(), 15)
            self.hush.finish(True)
            self.wait(lambda: len(self.hush.lib.segments(uid)) == 2)
            self.idle()
        self.assertEqual((run.call_args.args[10], [r["text"] for r in run.call_args.args[11]]), (10, ["Sudah diperbaiki"]))
        self.assertEqual([r["text"] for r in self.hush.lib.segments(uid)], ["Sudah diperbaiki", "Tambahan"])
        row = self.hush.lib.get(uid)
        self.assertEqual((row["since"], row["state"]), (0, "ready"))
        self.assertAlmostEqual(row["duration"], 15, delta=1)
        data = audio.sound(self.hush.lib.folder(uid) / "mic.wav")
        self.assertEqual((int(data[16000 * 9]), int(data[16000 * 12])), (4000, 0), "the first part is untouched")

    def test_silence_after_going_on_keeps_what_was_there(self):
        uid = self.meeting("Diam", "[00:01] A · Tetap", notes="Catatan", since=5.0)
        with patch("hush.speech.transcribe_meeting", return_value=[]):
            self.hush.transcribe(uid)
            self.wait(lambda: self.hush.lib.get(uid)["state"] == "ready" and not self.hush.job)
        row = self.hush.lib.get(uid)
        self.assertEqual((len(self.hush.lib.segments(uid)), row["stale"], row["since"], row["notes"]), (1, 0, 0, "Catatan"))
        self.assertNotIn("ucapan", self.toasts[-1] if self.toasts else "")

    def test_markdown_copies_follow_the_library(self):
        folder = Path(tempfile.mkdtemp())
        uid = self.meeting("Rapat: anggaran/2027?", notes=NOTES)
        (folder / "Milik saya.md").write_text("jangan disentuh", encoding="utf-8")
        self.hush.copyTo(QUrl.fromLocalFile(str(folder)))
        path = next(folder.glob("*anggaran*.md"))
        text = path.read_text(encoding="utf-8")
        self.assertIn("Rapat anggaran 2027", path.name)
        self.assertTrue(all(part in text for part in ('title: "Rapat: anggaran/2027?"', '  - "Dimas"', f"hush://meeting/{uid}", "## Keputusan", "sembilan ribu")))
        self.hush.setTitle(uid, "Anggaran")
        self.hush._write_copies()
        self.assertFalse(path.exists())
        path = next(folder.glob("*Anggaran.md"))
        self.hush.open(uid)
        self.sound(uid, seconds=160)
        self.hush.hushPart(80, 90)
        self.assertNotIn("survei kemarin", path.read_text(encoding="utf-8"))
        self.hush.remove(uid)
        self.assertFalse(path.exists())
        self.hush.restore(uid)
        self.hush._write_copies()
        path.write_text("ditulis ulang oleh orang lain", encoding="utf-8")
        self.hush.erase(uid)
        self.assertTrue(path.exists(), "a file that is no longer Hush's is left alone")
        self.assertEqual((folder / "Milik saya.md").read_text(encoding="utf-8"), "jangan disentuh")
        self.hush.copyTo(QUrl())
        self.assertEqual(self.hush.setting("copies"), "")

    def test_a_backup_brings_everything_to_another_computer(self):
        uid = self.meeting("Dicadangkan", notes=NOTES, jottings="Punya saya")
        self.sound(uid)
        self.hush.lib.remember(uid, "Kapan?", "Januari [1]")
        target = Path(tempfile.mkdtemp()) / "Hush.zip"
        self.hush.backup(QUrl.fromLocalFile(str(target)))
        self.wait(target.exists)
        self.idle()
        self.assertEqual(list(self.hush.lib.root.glob(".backup-*")), [])
        other = Library(tempfile.mkdtemp())
        mine = other.new("Sudah ada")
        self.assertGreaterEqual(keep.restore(other, target), 1)
        row = other.get(uid)
        self.assertEqual((row["notes"], row["jottings"], len(other.segments(uid)), other.questions(uid)[0]["answer"]), (NOTES, "Punya saya", 15, "Januari [1]"))
        self.assertEqual((audio.duration(other.folder(uid)), [m["id"] for m in other.list("survei harga") if m["id"] == uid]), (10, [uid]))
        self.assertTrue(other.get(mine))
        self.assertEqual(keep.restore(other, target), 0, "nothing is doubled")
        other.close()
        bad = target.with_name("bad.zip")
        bad.write_bytes(b"not a zip")
        with zipfile.ZipFile(target.with_name("evil.zip"), "w") as box:
            box.write(self.hush.lib.path, "library.sqlite3")
            box.writestr(f"{uid}/../../evil.txt", "x")
        clean = Library(Path(tempfile.mkdtemp()) / "a" / "b")
        self.assertRaises(ValueError, keep.restore, clean, bad)
        keep.restore(clean, target.with_name("evil.zip"))
        self.assertEqual(list(clean.root.parent.parent.rglob("evil.txt")), [])
        clean.close()

    def test_links_open_a_meeting_and_nothing_else(self):
        uid = self.meeting("Tautan")
        self.assertEqual(system.linked(f"hush://meeting/{uid}"), uid)
        for bad in ("hush://record", "hush://meeting/../../x", "https://meeting/abc", "hush://meeting/a b", ""):
            self.assertEqual(system.linked(bad), "")
        self.hush.follow(uid)
        self.assertEqual((self.hush.meeting["id"], self.window.property("page")), (uid, "meeting"))
        self.hush.follow("tidakada")
        self.assertIn("tautan", self.toasts[-1])

    def test_space_and_arrows_move_the_sound(self):
        uid = self.meeting("Putar")
        self.sound(uid, seconds=160)
        self.hush.open(uid)
        QTest.qWait(60)
        view = self.items("MeetingView")[0]
        self.window.requestActivate()
        view.forceActiveFocus()
        view.setProperty("position", 60.0)
        QTest.keyClick(self.window, Qt.Key_Right)
        self.assertAlmostEqual(view.property("position"), 65, delta=0.5)
        QTest.keyClick(self.window, Qt.Key_Left)
        self.assertAlmostEqual(view.property("position"), 60, delta=0.5)

    @unittest.skipUnless(sys.platform == "win32", "Windows")
    def test_hush_can_leave_screen_shares(self):
        import ctypes
        from ctypes import wintypes
        windows = []
        with patch("ctypes.windll", create=True) as fake:
            system.hide_from_screens([self.window], True)
            windows = [c.args[1] for c in fake.user32.SetWindowDisplayAffinity.call_args_list]
        self.assertEqual(windows, [0x11] if system.can_hide() else [])

    def test_the_list_keeps_its_place(self):
        for i in range(40):
            self.hush.lib.new(f"Isi {i}")
        self.hush.changed.emit()
        self.hush.set("shelf", False)
        self.go("meetings")
        rows = next(i for i in self.items("QQuickListView") if i.isVisible() and i.property("count") >= 40)
        rows.setProperty("contentY", 900.0)
        self.hush.changed.emit()
        self.assertAlmostEqual(rows.property("contentY"), 900, delta=80)
        self.go("home")
        self.go("meetings")
        self.assertAlmostEqual(rows.property("contentY"), 900, delta=80)
        self.hush.find("isi 3")
        self.hush.find("")
        self.hush.set("shelf", True)

    def test_z_new_views_draw_without_errors(self):
        uid = self.meeting("Gambar", notes=NOTES, jottings="Saya")
        for binned in ("", "2026-12-01 00:00:00"):
            self.hush.lib.update(uid, binned=binned)
            self.hush.changed.emit()
            self.hush.open(uid)
            QTest.qWait(30)
            self.go("meetings", "::bin")
        self.go("settings")
        view = self.items("SettingsView")[0]
        for tab in range(6):
            view.setProperty("tab", tab)
            QTest.qWait(20)
        for item in [o for o in self.window.findChildren(QObject) if o.metaObject().className().startswith("Dialogue")]:
            QMetaObject.invokeMethod(item, "open")
            self.app.processEvents()
            QMetaObject.invokeMethod(item, "close")
        self.assertEqual([p for p in test_app.problems if "propertyCache" not in p], [])


class RecorderTests(unittest.TestCase):
    def recorder(self, first=0.0):
        folder, woke = Path(tempfile.mkdtemp()), []
        rec = audio.Recorder(folder, None, first, lambda: woke.append(1))
        rec.began = time.monotonic() - first
        return rec, folder, woke

    def test_sleep_is_not_counted(self):
        rec, folder, woke = self.recorder()
        rec.ASLEEP = 0.5
        clock = [1000.0]
        rec.began = 990.0
        with patch("hush.audio.time.monotonic", lambda: clock[0]):
            writer = threading.Thread(target=rec._drain, daemon=True)
            writer.start()
            time.sleep(0.2)
            clock[0] += 3600
            rec.inbox.put(())
            for _ in range(100):
                if woke:
                    break
                time.sleep(0.02)
            self.assertAlmostEqual(rec.clock(), 10, delta=0.1)
            rec.inbox.put(None)
            writer.join(3)
        self.assertEqual(woke, [1])

    def test_a_recording_goes_on_at_its_end_and_damage_is_refused(self):
        rec, folder, _ = self.recorder()
        track = audio.Track(rec, audio.MIC, 16000, 1)
        track.write(np.full(32000, 500, "<i2"))
        track.wav.close()
        again = audio.Recorder(folder, None, 2.0)
        again.began = time.monotonic() - 2
        mic, call = audio.Track(again, audio.MIC, 16000, 1), audio.Track(again, audio.CALL, 16000, 1)
        for track in (mic, call):
            track.process(track.source, np.full(16000, 900, "<i2").tobytes(), again.began + 3)
            track.wav.close()
        first, second = audio.sound(folder / "mic.wav"), audio.sound(folder / "call.wav")
        self.assertEqual((int(first[1000]), len(first), int(second[1000])), (500, 48000 - audio.Resampler(16000).half, 0))
        self.assertAlmostEqual(len(second) / 16000, 3, delta=0.1)
        self.assertEqual(again.hush_back(30)[0], 2.0, "what was finished earlier is not touched by the hush button")
        (folder / "bad.wav").write_bytes(b"RIFF0000WAVE")
        self.assertRaises(ValueError, audio.WavFile.again, folder / "bad.wav")

    def test_only_new_sound_is_transcribed_and_people_keep_their_names(self):
        folder = Path(tempfile.mkdtemp())
        wav = audio.WavFile(folder / "mic.wav")
        wav.write(np.zeros(16000 * 20, "<i2"))
        wav.close()
        heard = []

        def fake(samples, *rest):
            heard.append(len(samples) / 16000)
            return [{"start": 1.0, "end": 3.0, "text": "satu", "words": []}, {"start": 4.0, "end": 7.0, "text": "dua", "words": []}]
        prints = {(1.0, 3.0): [1.0, 0.0], (4.0, 7.0): [0.0, 1.0], (2.0, 9.0): [1.0, 0.0]}
        before = [{"start": 2.0, "end": 9.0, "speaker": "Rani", "text": "tadi"}, {"start": 9.0, "end": 9.5, "speaker": "Pembicara 2", "text": "ya"}]
        with patch.object(speech, "transcribe_long", fake), patch("hush.voices.available", return_value=True), patch("hush.voices.turns", return_value=[(1.0, 3.0, 1), (4.0, 7.0, 2)]), \
                patch("hush.voices.voice_print", lambda samples, spans: prints.get(tuple(spans[0]))):
            rows = speech.transcribe_meeting(folder, "m", {"me": "Saya", "them": "Peserta", "speaker": "Pembicara"}, since=10.0, before=before)
        self.assertEqual(heard, [10.0])
        self.assertEqual([(r["start"], r["speaker"]) for r in rows], [(11.0, "Rani"), (14.0, "Pembicara 3")])

    @unittest.skipUnless(dictate.supported(), "Windows")
    def test_shortcuts_report_when_they_are_taken(self):
        choice = ("test", 0x0002 | 0x0001 | 0x0004, 0x87)          # F24, which no keyboard has
        one, two = dictate.Hotkey(lambda: None, (choice,)), dictate.Hotkey(lambda: None, (choice,))
        one.start(), one.ready.wait(3)
        two.start(), two.ready.wait(3)
        self.assertEqual((one.ok, two.ok), (True, False))
        one.stop(), one.join(3)
