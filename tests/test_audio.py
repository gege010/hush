from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import wave

import numpy as np

from hush import audio, speech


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
        self.track.process(np.full(int(48000 * length) * 2, value, "<i2").tobytes(), rec.began + at)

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

    def test_hush_back_erases_what_was_written_and_what_is_in_flight(self):
        rec = self.recorder()
        rec.began = time.monotonic() - 2
        self.push(rec, 1.0, 1.0)
        rec.hush_back(30)
        self.push(rec, 1.5)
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
