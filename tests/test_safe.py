"""Things that go wrong at the worst moment: hushing while a model works, closing halfway, full disks and locked files."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import QObject, Qt, QUrl
from PySide6.QtTest import QTest

from hush import audio, catalog, keep, speech
from hush.backend import Backend
from hush.engine import Engine
from hush.library import Library, parse_transcript, without
from sample import NOTES, TALK
from tests import test_app, test_more
from tests.test_ai import ANSWER, FakeEngine

SECRET = "[00:01] A · Selamat pagi\n[00:05] A · Bonus Rani sepuluh juta\n[00:09] A · Lanjut"


class Slow(FakeEngine):
    """Answers only when told to, or when stopped."""
    def __init__(self, *replies):
        super().__init__(*replies)
        self.begun, self.go_on, self.used = threading.Event(), threading.Event(), 0

    def chat(self, model, messages, schema=None, on_text=None, cancelled=None, **options):
        self.used += 1
        if self.used == 1:
            self.begun.set()
            while not self.go_on.wait(0.01):
                if cancelled():
                    raise catalog.Cancelled
        return super().chat(model, messages, schema, on_text, cancelled)


class SafeTests(unittest.TestCase):
    setUpClass, tearDownClass, setUp = classmethod(test_app.AppTests.setUpClass.__func__), classmethod(test_app.AppTests.tearDownClass.__func__), test_app.AppTests.setUp
    wait, idle, press, items, point = (getattr(test_app.AppTests, name) for name in ("wait", "idle", "press", "items", "point"))
    meeting, sound, go = (getattr(test_more.MoreTests, name) for name in ("meeting", "sound", "go"))

    def recorder(self):
        """Record without a microphone."""
        def start(rec, mic=None, speaker=None):
            rec.began = time.monotonic() - rec.first
            rec.writer = threading.Thread(target=rec._drain, daemon=True)
            rec.writer.start()
            rec._track("mic", 16000, 1)
        found = [patch.object(audio.Recorder, "start", start), patch("hush.audio.microphones", return_value=[{"name": "M", "index": 1}]), patch("hush.audio.default_microphone", lambda rows: rows[0]),
                 patch("hush.audio.speakers", return_value=[]), patch("hush.speech.live_model", return_value=None), patch("hush.detect.current_call", return_value="")]
        for one in found:
            one.start()
            self.addCleanup(one.stop)

    # Hushing while something works -----------------------------------------------------

    def test_going_on_says_so_when_the_old_sound_is_held(self):
        uid = self.hush.lib.new("Rapat")
        self.hush.lib.update(uid, state="ready", duration=5.0)
        (self.hush.lib.folder(uid) / audio.GONE).touch()
        said = []
        self.hush.toast.connect(lambda text, *rest: said.append(text))
        with patch("hush.audio.drop", return_value=False):
            self.hush.goOn(uid)
        self.assertEqual((said, self.hush.rec), ([self.hush._text["e_locked"]], None))

    def test_hushing_while_notes_are_written_starts_them_over(self):
        uid = self.meeting("Bonus", SECRET)
        self.hush.open(uid)
        self.hush.engine = engine = Slow({**ANSWER, "overview": "Aman."})
        self.hush.writeNotes(uid)
        self.wait(engine.begun.is_set)
        self.hush.hushPart(5, 9)
        self.wait(lambda: self.hush.lib.get(uid)["notes"])
        self.idle()
        self.assertEqual(len(engine.seen), 1, "the first answer was thrown away")
        self.assertNotIn("Bonus Rani", engine.seen[-1][1]["content"])
        self.assertEqual((self.hush.lib.get(uid)["state"], self.hush.lib.get(uid)["stale"]), ("ready", 0))

    def test_notes_that_were_just_finished_are_not_saved_after_hushing(self):
        uid = self.meeting("Telat", SECRET)
        self.hush.open(uid)
        self.hush.engine = engine = FakeEngine({**ANSWER, "overview": "Bonus Rani sepuluh juta."}, {**ANSWER, "overview": "Aman."})
        self.hush.writeNotes(uid)
        end = time.monotonic() + 5
        while self.hush.job or not self.hush.jobs.empty():          # the worker is done, the window has not heard yet
            self.assertLess(time.monotonic(), end)
            time.sleep(0.01)
        self.hush.hushPart(5, 9)
        self.wait(lambda: self.hush.lib.get(uid)["notes"])
        self.idle()
        self.assertNotIn("sepuluh", self.hush.lib.get(uid)["notes"])
        self.assertEqual(len(engine.seen), 2)

    def test_hushing_another_meeting_at_the_last_moment_keeps_the_notes(self):
        other, uid = self.meeting("Lain", SECRET), self.meeting("Ini", SECRET)
        self.hush.engine = FakeEngine({**ANSWER, "overview": "Aman."})
        handed, end, settle = threading.Event(), threading.Event(), self.hush._settle

        def slow(what):
            if threading.current_thread() is not threading.main_thread():
                handed.set()
                end.wait(5)
            settle(what)
        with patch.object(self.hush, "_settle", slow):
            self.hush.writeNotes(uid)
            self.assertTrue(handed.wait(5))          # handed in, but the window has not heard and the job has not ended
            self.hush.open(other)
            self.hush.hushPart(5, 9)
            for _ in range(5):
                self.app.processEvents()
            end.set()
            self.idle()
        self.assertIn("Aman.", self.hush.lib.get(uid)["notes"])

    def test_unfinished_work_from_a_backup_does_not_hang(self):
        uid = self.meeting("Cadangan", SECRET, state="writing")
        target = Path(tempfile.mkdtemp()) / "a.zip"
        keep.backup(self.hush.lib.path, target)
        self.hush.lib.delete(uid)
        keep.restore(self.hush.lib, target)
        self.hush.remove(uid)          # before Hush got to it
        self.assertEqual(self.hush.lib.get(uid)["state"], "ready")
        self.hush.lib.delete(uid)
        real = keep.restore

        def damaged(*rest):
            real(*rest)
            raise ValueError("bad_backup")
        with patch("hush.keep.restore", damaged), patch.object(self.hush, "notes_model", return_value=""):
            self.hush.bringBack(QUrl.fromLocalFile(str(target)))
            self.idle()
        self.assertEqual(self.hush.lib.get(uid)["state"], "ready")

    def test_hushing_stops_where_the_sound_stops(self):
        uid = self.meeting("Ujung", SECRET)
        self.sound(uid, seconds=10)
        self.hush.open(uid)
        self.hush.hushPart(9, 12)
        self.assertEqual([(q["start"], q["end"]) for q in self.hush.lib.quiet(uid)], [(9, 10)])

    def test_hushing_while_an_answer_is_written_asks_again(self):
        uid = self.meeting("Tanya", SECRET)
        self.hush.open(uid)
        self.hush.setScope("")
        self.hush.engine = engine = Slow("Aman [1].")
        self.hush.ask("Berapa bonus?")
        self.wait(engine.begun.is_set)
        self.hush.hushPart(5, 9)
        self.idle()
        self.assertEqual([r["answer"] for r in self.hush.lib.questions(uid)], ["Aman [1]."])
        self.assertNotIn("Bonus Rani", engine.seen[-1][-1]["content"])

    def test_hushing_while_transcribing_hears_the_silence(self):
        uid = self.meeting("Ulang", SECRET)
        self.sound(uid)
        self.hush.open(uid)
        begun, calls = threading.Event(), []

        def hear(folder, *rest, **more):
            calls.append(bool(audio.sound(Path(folder) / "mic.wav")[16000 * 6]))
            if len(calls) == 1:
                begun.set()
                while not rest[8]():
                    time.sleep(0.01)
                raise catalog.Cancelled
            return [{"start": 1.0, "end": 2.0, "speaker": "A", "text": "Selamat pagi"}]
        self.hush.set("auto_notes", False)
        with patch("hush.speech.transcribe_meeting", side_effect=hear):
            self.hush.transcribeWith(uid, "s", "", 0)
            self.wait(begun.is_set)
            self.hush.hushPart(5, 9)
            self.idle()
        self.hush.set("auto_notes", True)
        self.assertEqual(calls, [True, False])
        self.assertEqual([r["text"] for r in self.hush.lib.segments(uid)], ["Selamat pagi"])

    def test_hushed_words_leave_titles_tasks_headings_and_loose_answers(self):
        lib = self.hush.lib
        uid = self.meeting("Bonus Rani", SECRET, notes="Rapat pagi.\n\n## Bonus tim\n- [ ] Bayar bonus\n- Bonus naik [00:09]\n- Lanjut [00:09]", auto_title=1)
        mine = self.meeting("Bonus Rani", SECRET)
        lib.remember("*", "Berapa?", "Bonus Rani sepuluh juta.", "[]")
        for one in (uid, mine):
            self.hush.open(one)
            self.hush.hushPart(5, 9)
        row = lib.get(uid)
        self.assertEqual((row["title"], lib.get(mine)["title"]), ("", "Bonus Rani"), "a title the user wrote stays")
        self.assertEqual(row["notes"], "Rapat pagi.\n\n## tim\n- Lanjut [00:09]")
        self.assertEqual([t for t in lib.tasks(uid)], [])
        self.assertEqual(lib.questions("*"), [])

    def test_a_correction_while_notes_are_written_marks_them_old(self):
        uid = self.meeting("Koreksi", SECRET)
        self.hush.open(uid)
        self.hush.engine = engine = Slow(ANSWER)
        self.hush.writeNotes(uid)
        self.wait(engine.begun.is_set)
        self.hush.editSegment(self.hush.segments[0]["id"], "Selamat sore")
        engine.go_on.set()
        self.idle()
        self.assertTrue(self.hush.meeting["stale"])

    # Recording on -------------------------------------------------------------------------

    def test_going_on_after_a_transcript_without_times_keeps_it(self):
        uid = self.hush.lib.new("Impor")
        self.hush.lib.set_segments(uid, parse_transcript("Baris satu\nBaris dua"))
        self.recorder()
        self.hush.set("auto_notes", False)
        with patch("hush.speech.transcribe_meeting", side_effect=lambda *a, **k: [{"start": a[10] + 1, "end": a[10] + 2, "speaker": "Saya", "text": "Baru"}]):
            self.hush.goOn(uid)
            self.assertTrue(self.hush.recording["on"])
            self.hush.open(uid)
            self.assertEqual((self.hush.meeting["busy"], self.hush.meeting["recording"]), (True, True))
            self.hush.writeNotes(uid)
            self.hush.transcribe(uid)
            self.assertTrue(self.hush.jobs.empty(), "a meeting that is being recorded waits")
            self.hush.finish(True)
            self.wait(lambda: len(self.hush.lib.segments(uid)) == 3)
            self.idle()
        self.hush.set("auto_notes", True)
        self.assertEqual([r["text"] for r in self.hush.lib.segments(uid)], ["Baris satu", "Baris dua", "Baru"])

    def test_transcribing_again_keeps_words_whose_sound_is_gone(self):
        uid = self.meeting("Lama", "[00:01] A · Suaranya sudah dihapus", duration=20.0)
        wav = audio.WavFile(self.hush.lib.folder(uid) / "mic.wav")
        wav.write(np.zeros(16000 * 12, "<i2"))
        wav.write(np.full(16000 * 8, 3000, "<i2"))
        wav.close()
        self.assertAlmostEqual(audio.begins(self.hush.lib.folder(uid)), 12)
        self.hush.set("auto_notes", False)
        with patch("hush.speech.transcribe_meeting", return_value=[{"start": 13.0, "end": 14.0, "speaker": "A", "text": "Baru"}]) as run:
            self.hush.transcribeWith(uid, "s", "id", 0)
            self.idle()
        self.hush.set("auto_notes", True)
        self.assertEqual(run.call_args.args[10], 12)
        self.assertEqual([r["text"] for r in self.hush.lib.segments(uid)], ["Suaranya sudah dihapus", "Baru"])

    def test_what_was_typed_last_is_kept_however_the_recording_ends(self):
        self.recorder()
        self.hush.record("", "")
        uid = self.hush.rec_uid
        QTest.qWait(50)
        area = next(i for i in self.items("Area") if i.isVisible())
        area.setProperty("text", "Baris terakhir")
        with patch.object(self.hush, "transcribe"):
            self.hush.finish(True, False)
        self.assertEqual((self.hush.lib.get(uid)["jottings"], self.window.property("page"), self.hush.meeting["id"]), ("Baris terakhir", "meeting", uid))
        # And when it goes on, the page shows what was changed since.
        self.hush.lib.update(uid, state="ready")
        self.hush.setJottings(uid, "Diubah")
        self.hush.goOn(uid)
        QTest.qWait(50)
        self.assertEqual(area.property("text"), "Diubah")
        # A call that ends by itself does not pull the user away from another page.
        self.go("tasks")
        with patch.object(self.hush, "transcribe"):
            self.hush.finish(True, False)
        self.assertEqual(self.window.property("page"), "tasks")
        self.hush.lib.update(uid, state="ready")

    def test_another_meeting_opening_keeps_the_half_edited_one(self):
        one, two = self.meeting("Satu", notes="Asli"), self.meeting("Dua", notes="Punya dua")
        self.hush.open(one)
        self.go("meeting") if self.window.property("page") != "meeting" else None
        view = self.items("MeetingView")[0]
        editor = next(i for i in self.items("Area") if i.objectName() == "editor")
        editor.setProperty("text", "Sudah disunting")
        view.setProperty("editing", True)
        self.hush.open(two)
        QTest.qWait(50)
        self.assertEqual((self.hush.lib.get(one)["notes"], self.hush.lib.get(two)["notes"], view.property("editing")), ("Sudah disunting", "Punya dua", False))

    def test_a_calendar_names_the_recording_and_reminds(self):
        self.recorder()
        now = datetime.now().astimezone()
        event = lambda title, minutes, platform="Zoom": {"title": title, "start": (now + timedelta(minutes=minutes)).isoformat(), "platform": platform, "link": "", "people": ["Rani", "Dimas"]}
        self.hush._upcoming = [event("Sudah lama", -50), event("Rapat anggaran", 0), event("Nanti", 60)]
        self.assertEqual([e["title"] for e in self.hush.upcoming], ["Rapat anggaran", "Nanti"])
        self.hush._told_event = ""
        self.hush.seen_call = ""
        with patch("hush.detect.supported", return_value=True):
            self.hush._watch()
            self.assertEqual((self.hush.prompt["kind"], self.hush.prompt["text"]), ("started", "Rapat anggaran mulai sekarang"))
            self.hush._watch()
            self.assertTrue(self.hush.prompt["text"], "it stays for a moment")
            self.hush.dismissPrompt()
            self.hush._watch()
            self.assertEqual(self.hush.prompt["kind"], "", "said once")
        self.hush.record("", "Google Meet")
        self.assertEqual(self.hush.recording["title"], "Rapat baru", "another platform is another meeting")
        self.hush.finish(False)
        self.hush.record("", "Zoom")
        uid = self.hush.rec_uid
        self.assertEqual((self.hush.recording["title"], self.hush.lib.people(uid)), ("Rapat anggaran", ["Dimas", "Rani"]))
        self.hush.finish(False)
        self.hush._upcoming = []

    def test_silence_from_every_device_is_said_once(self):
        self.recorder()
        heard = []
        self.hush.alarm.connect(heard.append)
        self.hush.record("Bisu", "")
        self.hush._watch()
        self.hush._deaf = time.monotonic() - 1
        self.hush._watch()
        self.hush._watch()
        self.assertEqual(len(heard), 1)
        self.hush._deaf = time.monotonic() - 1
        self.hush.rec.heard = True
        self.hush._watch()
        self.assertEqual(len(heard), 1)
        self.hush.finish(False)
        self.hush.alarm.disconnect(heard.append)

    # Closing halfway -------------------------------------------------------------------------

    def test_closing_halfway_goes_on_after_the_next_start(self):
        root = Path(tempfile.mkdtemp())
        lib = Library(root)
        talk, cut, gone = lib.new("Ditranskripsi", state="transcribing"), lib.new("Diimpor", state="waiting"), lib.new("Hilang", state="waiting")
        written = lib.new("Disusun", state="writing")
        lib.set_segments(written, parse_transcript(TALK))
        source = root / "asli.wav"
        for path in (lib.folder(talk) / "mic.wav", source, lib.folder(cut) / ".import.wav"):
            wav = audio.WavFile(path)
            wav.write(np.full(16000 * 2, 3000, "<i2"))
            wav.close()
        (lib.folder(cut) / ".source").write_text(str(source), encoding="utf-8")
        (lib.folder(gone) / ".source").write_text(str(root / "tidak ada.wav"), encoding="utf-8")
        lib.close()
        other = Backend(root, False)
        other.engine, real = FakeEngine(ANSWER), other.engine
        try:
            with patch.object(other, "speech_model", lambda: "s"), patch.object(other, "notes_model", lambda: "m"), \
                    patch("hush.speech.transcribe_meeting", return_value=[{"start": 0.5, "end": 1.0, "speaker": "A", "text": "Terdengar"}]):
                other._resume()
                self.wait(lambda: not other.job and other.jobs.empty() and not other.waiting)
                for _ in range(5):
                    self.app.processEvents()
            states = {uid: other.lib.get(uid)["state"] for uid in (talk, cut, gone, written)}
            self.assertEqual(states, {talk: "ready", cut: "ready", gone: "failed", written: "ready"})
            self.assertTrue(all(other.lib.get(u)["notes"] for u in (talk, cut, written)))
            self.assertAlmostEqual(other.lib.get(cut)["duration"], 2, delta=0.1)
            self.assertFalse((other.lib.folder(cut) / ".source").exists())
        finally:
            other.engine = real
            other.shutdown()

    def test_work_that_closing_cut_off_is_not_marked_as_done(self):
        root = Path(tempfile.mkdtemp())
        other = Backend(root, False)
        uid = other.lib.new("Panjang")
        other.lib.set_segments(uid, parse_transcript("[00:01] A · Teks langsung"))
        begun = threading.Event()

        def hear(*rest, **more):
            begun.set()
            while not rest[9]():
                time.sleep(0.01)
            raise catalog.Cancelled
        with patch.object(other, "speech_model", lambda: "s"), patch("hush.speech.transcribe_meeting", side_effect=hear):
            other.transcribe(uid)
            self.wait(begun.is_set)
            other.shutdown()
        lib = Library(root)
        self.assertEqual(lib.get(uid)["state"], "transcribing")
        lib.close()

    def test_a_meeting_can_leave_the_queue(self):
        first, second = self.meeting("Satu", SECRET), self.meeting("Dua", SECRET)
        source = Path(tempfile.mkdtemp()) / "Suara.wav"
        wav = audio.WavFile(source)
        wav.write(np.full(16000, 3000, "<i2"))
        wav.close()
        self.hush.engine = engine = Slow(ANSWER)
        self.hush.writeNotes(first)
        self.wait(engine.begun.is_set)
        self.hush.writeNotes(second)
        self.hush.writeNotes(second)
        self.hush.importFile(QUrl.fromLocalFile(str(source)))
        brought = self.hush.meeting["id"]
        self.assertEqual(self.hush.waiting, [second, brought])
        self.hush.leaveQueue(second)
        self.hush.leaveQueue(brought)
        QTest.qWait(50)
        self.assertEqual((self.hush.waiting, self.hush.lib.get(brought), self.hush.lib.get(second)["state"]), ([], None, "ready"))
        engine.go_on.set()
        self.idle()
        self.assertEqual((bool(self.hush.lib.get(first)["notes"]), self.hush.lib.get(second)["notes"]), (True, ""))

    def test_stopping_an_import_leaves_nothing(self):
        source = Path(tempfile.mkdtemp()) / "Suara.wav"
        source.write_bytes(b"x")
        begun = threading.Event()

        def bring(path, target, cancelled):
            begun.set()
            while not cancelled():
                time.sleep(0.01)
            raise InterruptedError
        with patch("hush.audio.import_audio", side_effect=bring):
            self.hush.importFile(QUrl.fromLocalFile(str(source)))
            uid = self.hush.meeting["id"]
            self.wait(begun.is_set)
            said = len(self.toasts)
            self.hush.stopWork()
            self.idle()
        self.assertEqual((self.hush.lib.get(uid), self.hush.lib.folder(uid).exists(), len(self.toasts)), (None, False, said))

    # Files that cannot be written ---------------------------------------------------------------

    def test_one_copy_that_fails_does_not_stop_the_others(self):
        folder = Path(tempfile.mkdtemp())
        self.hush.copyTo(QUrl.fromLocalFile(str(folder)))
        locked, free = self.meeting("Terkunci", SECRET), self.meeting("Bebas", SECRET)
        self.hush._to_copy = {locked, free}
        self.hush._write_copies()
        path = Path(self.hush.lib.get(locked)["copy"])
        real = os.replace
        with patch("hush.keep.os.replace", side_effect=lambda a, b: (_ for _ in ()).throw(PermissionError()) if Path(b) == path else real(a, b)):
            for uid in (locked, free):
                self.hush.open(uid)
                self.hush.hushPart(5, 9)
        self.assertNotIn("sepuluh", Path(self.hush.lib.get(free)["copy"]).read_text(encoding="utf-8"))
        self.assertIn("sepuluh", path.read_text(encoding="utf-8"))
        self.assertIn(locked, self.hush._due().read_text(encoding="utf-8"))
        self.hush._to_copy = set()          # as after a restart
        self.hush._read_due()
        self.hush._write_copies()
        self.assertNotIn("sepuluh", path.read_text(encoding="utf-8"))
        self.assertFalse(self.hush._due().exists())
        # A meeting of which nothing is left, or that is thrown away while its file is locked, leaves no copy either.
        self.hush.open(locked)
        self.hush.hushPart(0, 60)
        self.assertEqual((path.exists(), self.hush.lib.get(locked)["copy"]), (False, ""))
        path = Path(self.hush.lib.get(free)["copy"])
        with patch("pathlib.Path.unlink", side_effect=PermissionError()):
            self.hush._take_back(self.hush.lib.get(free))
        self.assertEqual(self.hush._to_drop, {str(path): free})
        self.hush._write_copies()
        self.assertFalse(path.exists())
        self.hush.copyTo(QUrl())

    def test_a_copy_is_known_by_its_mark_whatever_the_title(self):
        folder, words = Path(tempfile.mkdtemp()), self.hush._text
        row = {"id": "abc", "title": "a --- b v1.2", "created": "2026-12-01 08:00:00", "duration": 60, "platform": "", "folder": "", "notes": "N", "jottings": "", "copy": ""}
        path = keep.write_copy(folder, row, [], [f"Orang nomor {i}" for i in range(400)], words)
        self.assertEqual(Path(path).name, "2026-12-01 a --- b v1.2.md")
        self.assertEqual(keep.write_copy(folder, row, [], [], words), path)
        other = keep.write_copy(folder, row | {"id": "xyz"}, [], [], words)
        self.assertNotEqual(other, path)
        self.assertEqual(len(list(folder.iterdir())), 2)
        keep.drop_copy(path, "xyz")
        self.assertTrue(Path(path).exists(), "it belongs to another meeting")
        long = keep.write_copy(folder, row | {"id": "l", "title": "会議" * 80}, [], [], words)
        self.assertLess(len(Path(long).name.encode()), 200)

    def test_a_full_disk_is_said_and_the_recording_goes_on(self):
        said, rec = [], audio.Recorder(tempfile.mkdtemp(), on_full=lambda: said.append(1))
        rec.began = time.monotonic()
        rec.writer = threading.Thread(target=rec._drain, daemon=True)
        rec.writer.start()
        track = rec._track("mic", 16000, 1)
        block = np.full(800, 5000, "<i2").tobytes()

        class Full:
            def __init__(self, handle):
                self.handle, self.full = handle, False

            def write(self, data):
                if self.full and len(data) > 100:
                    return self.handle.write(data[:333])          # half a sample more than fits
                return self.handle.write(data)

            def __getattr__(self, name):
                return getattr(self.handle, name)
        track.wav.handle = disk = Full(track.wav.handle)
        for full in (False, True, False):
            disk.full = full
            for _ in range(4):
                track.feed(block)
                time.sleep(0.05)
            self.wait(rec.inbox.empty)
            time.sleep(0.03)
        rec.stop()
        samples = audio.sound(rec.folder / "mic.wav")
        self.assertEqual(said, [1])
        self.assertTrue(set(np.unique(samples[800:-800])) <= set(range(4990, 5011)) | {0} or np.abs(samples).max() < 5400, "no noise where writing broke off")
        self.assertGreater(len(samples), 16000 * 0.4)

    def test_sound_that_is_playing_is_deleted_later(self):
        uid = self.meeting("Diputar")
        self.sound(uid)
        folder = self.hush.lib.folder(uid)
        real = Path.unlink
        with patch("pathlib.Path.unlink", autospec=True, side_effect=lambda p, **k: (_ for _ in ()).throw(PermissionError()) if p.suffix == ".wav" else real(p, **k)):
            self.assertFalse(audio.drop(folder))
        self.assertEqual((audio.tracks(folder), (folder / "mic.wav").exists()), ([], True))
        self.hush._sweep()
        self.assertFalse((folder / "mic.wav").exists() or (folder / audio.GONE).exists())

    def test_an_erased_meeting_that_was_open_goes_at_the_next_start(self):
        lib = Library(tempfile.mkdtemp())
        uid = lib.new("Dibuka")
        (lib.folder(uid) / "mic.wav").write_bytes(b"x")
        with patch("shutil.rmtree"):
            lib.delete(uid)
        self.assertTrue(lib.folder(uid).exists())
        lib.close()
        lib = Library(lib.root)
        self.assertFalse(lib.folder(uid).exists())
        lib.close()

    def test_only_sound_is_a_track(self):
        uid = self.meeting("Berkas lain")
        self.sound(uid)
        for name in ("Catatan.docx", "Thumbs.db", ".import.wav", "peaks.json"):
            (self.hush.lib.folder(uid) / name).write_bytes(b"x")
        self.assertEqual([p.name for p in audio.tracks(self.hush.lib.folder(uid))], ["mic.wav"])

    def test_exports_say_when_the_file_is_locked(self):
        uid = self.meeting("Ekspor v1.2", notes=NOTES)
        self.hush.open(uid)
        folder = Path(tempfile.mkdtemp())
        self.hush.exportTo(QUrl.fromLocalFile(str(folder / "Rapat v1.2")))
        self.assertTrue((folder / "Rapat v1.2.md").exists())
        with patch("pathlib.Path.open", side_effect=PermissionError()):
            self.hush.exportTo(QUrl.fromLocalFile(str(folder / "a.pdf")))
        self.assertIn("aplikasi lain", self.toasts[-1])

    def test_text_files_of_other_programs_are_read(self):
        from hush.export import read_text
        path = Path(tempfile.mkdtemp()) / "a.txt"
        for encoding in ("utf-8", "utf-8-sig", "utf-16", "cp1252"):
            path.write_bytes("[00:01] Zoë · Café".encode(encoding))
            self.assertEqual(read_text(path), "[00:01] Zoë · Café", encoding)


class EngineTests(unittest.TestCase):
    def test_stop_cuts_the_wait_and_is_not_taken_for_a_crash(self):
        """A server that never answers, like a model that is still reading."""
        import socket
        with tempfile.TemporaryDirectory() as folder, socket.create_server(("127.0.0.1", 0)) as server, patch("hush.catalog.folder", return_value=Path(folder)):
            engine, stop = Engine(), threading.Event()
            engine.port, engine.key, engine.model_id, engine.way = server.getsockname()[1], "k", "m", "gpu"
            result = []

            def ask():
                try:
                    engine.chat("m", [], None, None, stop.is_set)
                except BaseException as exc:
                    result.append(type(exc))
            with patch.object(engine, "start"):
                thread = threading.Thread(target=ask, daemon=True)
                thread.start()
                with server.accept()[0]:
                    time.sleep(0.1)
                    stop.set()
                    engine.interrupt()
                    thread.join(3)
            self.assertEqual(result, [catalog.Cancelled])
            self.assertFalse((Path(folder) / "ways.json").exists(), "stopping must not make the model slower for ever")

    def test_closing_does_not_wait_for_a_loading_model(self):
        engine = Engine()
        engine.close()
        with self.assertRaises(catalog.Cancelled):
            engine.start("m")


class LiveTests(unittest.TestCase):
    def test_one_wrong_guess_does_not_fix_the_language(self):
        asked, heard = [], iter(["en", "id", "id"] + ["id"] * 30)

        def transcribe(samples, model, language="", vocabulary="", **options):
            asked.append(language)
            return [{"start": 0, "end": 1, "text": "x"}], language or next(heard)
        live = speech.Live("m", None, None)
        with patch("hush.speech.transcribe", side_effect=transcribe):
            for _ in range(13):
                live.words(np.zeros(10, np.float32))
        self.assertEqual(asked, ["", "", "", *["id"] * 8, "", "id"])

    def test_the_model_rests_when_nobody_speaks(self):
        with patch.dict(speech._loaded, {"m": object()}):
            speech._used[0] = time.monotonic()
            speech.rest()
            self.assertTrue(speech._loaded)
            speech._used[0] = time.monotonic() - 999
            speech.rest()
            self.assertFalse(speech._loaded)


if __name__ == "__main__":
    unittest.main()
