from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import wave

import numpy as np

from hush import audio, speech, voices


def read(path):
    with wave.open(str(path)) as wav:
        return np.frombuffer(wav.readframes(wav.getnframes()), "<i2")


class AudioTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())

    def recorder(self, listener=None):
        rec = audio.Recorder(self.folder, listener)
        rec.began = time.monotonic() - 100
        self.track = audio.Track(rec, audio.CALL, 48000, 2)
        rec.tracks[audio.CALL] = self.track
        return rec

    def push(self, rec, at, length=0.5, value=8000):
        self.track.process(self.track.source, np.full(int(48000 * length) * 2, value, "<i2").tobytes(), rec.began + at)

    def test_silent_gaps_keep_the_clock(self):
        rec = self.recorder()
        self.push(rec, 0.5)
        self.push(rec, 10)              # nothing played for nine seconds
        self.assertAlmostEqual(self.track.wav.frames / audio.RATE, 10, delta=0.1)
        self.track.wav.close()
        data = read(self.folder / "call.wav")
        self.assertEqual(int(abs(data[audio.RATE * 5])), 0)
        self.assertGreater(int(data[int(audio.RATE * 9.8)]), 7000)

    def test_off_the_record_is_never_written(self):
        heard = []
        rec = self.recorder(lambda kind, start, block: heard.append(int(np.abs(block).max())))
        self.push(rec, 0.5)
        rec.off_record = True
        self.push(rec, 1.0)
        rec.off_record = False
        self.push(rec, 1.5)
        self.track.wav.close()
        data = np.abs(read(self.folder / "call.wav"))
        self.assertEqual(int(data[int(audio.RATE * 0.6):int(audio.RATE * 0.9)].max()), 0)
        self.assertGreater(int(data[int(audio.RATE * 1.2)]), 7000)
        self.assertEqual(heard[1], 0)

    def test_sound_still_on_its_way_when_going_back_on_the_record_is_silent(self):
        rec = self.recorder()
        rec.began = time.monotonic() - 1
        rec.go_off_record(True)
        source, arrived = self.track.source, rec.began + 0.5
        rec.go_off_record(False)
        self.track.process(source, np.full(48000, 8000, "<i2").tobytes(), arrived)          # said while off, written after
        self.track.wav.close()
        self.assertEqual(int(np.abs(read(self.folder / "call.wav")).max()), 0)

    def test_another_headset_keeps_the_clock_and_the_pitch(self):
        rec = self.recorder()
        rec.began, rec.api = time.monotonic() - 5, None
        opened = []

        def plug(index, label=audio.CALL):
            opened.append(index)
            rec.streams[label] = type("S", (), {"close": lambda s: None})()
            rec._track(label, 44100, 1)
        self.push(rec, 1.0)
        with patch("hush.audio.rescan"), patch.object(rec, "_open_input", plug), patch.object(rec, "_open_loopback", plug):
            self.assertTrue(rec.switch(lambda: (None, 7)))
            self.assertFalse(rec.switch(lambda: (None, None)))
        tone = (np.sin(np.arange(44100) * 2 * np.pi * 440 / 44100) * 9000).astype("<i2")
        self.track.process(self.track.source, tone.tobytes(), rec.began + 4)
        self.track.wav.close()
        data = read(self.folder / "call.wav")
        self.assertEqual(opened, [7])
        self.assertAlmostEqual(len(data) / audio.RATE, 4, delta=0.1)
        spectrum = np.abs(np.fft.rfft(data[-8000:]))
        self.assertAlmostEqual(int(np.argmax(spectrum)) * 2, 440, delta=4)

    def test_long_recordings_are_read_in_parts_cut_at_silence(self):
        wav = audio.WavFile(self.folder / "mic.wav")
        block = np.full(audio.RATE * 60, 900, "<i2")
        for minute in range(25):
            wav.write(block)
        wav.silence(575, 577)
        wav.close()
        samples = audio.sound(self.folder / "mic.wav")
        parts = list(audio.pieces(samples))
        self.assertIsInstance(samples, np.memmap)
        self.assertEqual((parts[0][0], parts[-1][1], len(parts)), (0, len(samples), 3))
        self.assertTrue(all(a[1] == b[0] for a, b in zip(parts, parts[1:])))
        self.assertTrue(575 <= parts[0][1] / audio.RATE <= 577)
        calls = []

        def fake(part, model, language, vocabulary, words, report, cancelled, usual):
            calls.append(usual)
            report(1.0)
            return [{"start": 1.0, "end": 2.0, "text": "x", "words": [(1.0, 2.0, "x")]}], "id"
        with patch("hush.speech.transcribe", fake):
            rows = speech.transcribe_long(samples, "m", "", "", lambda f: None, lambda: False)
        self.assertEqual(calls, ["", "id", "id"])
        self.assertEqual([round(r["words"][0][0] - 1, 3) for r in rows], [round(p[0] / audio.RATE, 3) for p in parts])

    def test_a_remembered_voice_needs_a_clear_match(self):
        known = {"Rani": [1.0, 0.0, 0.0], "Dimas": [0.0, 1.0, 0.0]}
        prints = {"P 1": [0.9, 0.1, 0.42], "P 2": [0.62, 0.6, 0.5], "P 3": None, "P 4": [0.8, 0.0, 0.6]}
        self.assertEqual(voices.recognise(prints, known), {"P 1": "Rani"})

    def test_hush_back_erases_what_was_written_and_what_is_in_flight(self):
        rec = self.recorder()
        rec.began = time.monotonic() - 2
        self.push(rec, 1.0, 1.0)
        rec.hush_back(30)
        self.push(rec, 1.5)
        self.track.wav.close()
        self.assertEqual(int(np.abs(read(self.folder / "call.wav")).max()), 0)

    def test_devices_that_run_too_fast_or_too_slow_stay_on_the_clock(self):
        for speed in (1.004, 0.996):
            rec = self.recorder()
            for i in range(6000):          # five minutes, a quiet half second in every five
                self.push(rec, 0.05 * (i + 1), 0.05 * speed, 0 if i % 100 < 10 else 6000)
            self.track.wav.close()
            self.assertAlmostEqual(self.track.wav.frames / audio.RATE, 300, delta=0.25)
            data = np.abs(read(self.folder / "call.wav")) > 100
            edges = np.flatnonzero(np.diff(data.astype(int)))
            self.assertGreater(np.diff(edges).min(), 1500, "no hole inside the speech")

    def test_hush_back_reaches_a_device_that_is_ahead(self):
        rec = self.recorder()
        rec.began = time.monotonic() - 10
        self.push(rec, 9.5, 9.5)
        self.track.write(np.full(16000, 5000, "<i2"))          # half a second ahead of the clock
        rec.hush_back(30)
        self.track.wav.close()
        self.assertEqual(int(np.abs(read(self.folder / "call.wav")).max()), 0)

    def test_file_is_readable_after_a_crash(self):
        rec = self.recorder()
        self.push(rec, 0.5)
        self.assertGreater(len(read(self.folder / "call.wav")), 7000)      # never closed
        self.track.wav.close()

    def test_silence_part_of_a_saved_stereo_file(self):
        path = self.folder / "import.wav"
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(2), wav.setsampwidth(2), wav.setframerate(8000)
            wav.writeframes(np.full(8000 * 2 * 3, 900, "<i2").tobytes())
        audio.silence_file(path, 1, 2)
        data = read(path).reshape(-1, 2)
        self.assertEqual((int(data[7999, 0]), int(data[8000:16000].max()), int(data[16000, 1])), (900, 0, 900))

    def test_pause_does_not_count(self):
        rec = audio.Recorder(self.folder)
        rec.began = time.monotonic() - 10
        rec.pause(True)
        rec.pause_began -= 4
        self.assertAlmostEqual(rec.clock(), 6, delta=0.1)
        rec.pause(False)
        self.assertAlmostEqual(rec.clock(), 6, delta=0.1)

    def test_import_and_outline(self):
        source = self.folder / "source.wav"
        with wave.open(str(source), "wb") as wav:
            wav.setnchannels(1), wav.setsampwidth(2), wav.setframerate(44100)
            wav.writeframes((np.sin(np.arange(44100 * 2) / 20) * 9000).astype("<i2").tobytes())
        meeting = self.folder / "m"
        meeting.mkdir()
        self.assertAlmostEqual(audio.import_audio(source, meeting / "import.wav"), 2, delta=0.05)
        self.assertAlmostEqual(audio.duration(meeting), 2, delta=0.05)
        self.assertEqual(len(audio.peaks(meeting)), 600)


class SpeechTests(unittest.TestCase):
    def test_live_cuts_at_pauses_and_labels_time(self):
        lines = []
        live = speech.Live("x", lambda kind, row: lines.append((kind, row)), self.fail)
        loud, calm = np.full(1600, 5000, "<i2"), np.zeros(1600, "<i2")
        clock = 0.0
        for block in [calm] * 20 + [loud] * 30 + [calm] * 8 + [loud] * 5:
            live.feed("call", clock, block)
            clock += 0.1
        self.assertEqual(live.pending.qsize(), 1)
        live.finish()
        with patch("hush.speech.transcribe", return_value=([{"start": 0.1, "end": 1, "text": "Halo semua"}], "id")):
            live.run()
        self.assertEqual(len(lines), 2)
        self.assertAlmostEqual(lines[0][1]["start"], 2.0, delta=0.2)

    def test_echo_is_removed_but_replies_stay(self):
        call = [{"start": 1, "end": 4, "text": "Kita luncurkan tanggal lima belas Januari"}]
        mic = [{"start": 1.2, "end": 4.1, "text": "kita luncurkan tanggal lima belas januari"}, {"start": 5, "end": 6, "text": "Setuju, saya siapkan materinya"}]
        self.assertEqual([r["start"] for r in speech.without_echo(mic, call)], [5])

    def test_lines_split_when_the_speaker_changes(self):
        from hush import voices
        rows = [{"start": 0, "end": 4, "text": "", "words": [(0, 1, " Halo"), (1, 2, " semua"), (2.1, 3, " Hai"), (3, 4, " juga")]}]
        out = voices.label(rows, [(0, 2, 1), (2, 4, 2)], "Pembicara")
        self.assertEqual([(r["speaker"], r["text"]) for r in out], [("Pembicara 1", "Halo semua"), ("Pembicara 2", "Hai juga")])
