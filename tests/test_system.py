import hashlib
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import numpy as np

from hush import audio, speech, system


class Reply(io.BytesIO):
    status = 200


def release(tag, body=b"setup", digest=None):
    return json.dumps({"tag_name": tag, "assets": [{"name": "Hush-Setup.exe", "browser_download_url": "https://github.com/x", "size": len(body),
                                                    "digest": "sha256:" + (digest or hashlib.sha256(body).hexdigest())}]}).encode()


class UpdateTests(unittest.TestCase):
    def test_finds_only_newer_versions(self):
        for tag, found in (("v99.0.1", True), ("v0.1", False), ("", False)):
            with patch("hush.net.open_url", return_value=Reply(release(tag))):
                self.assertEqual(bool(system.newest()), found, tag)
        with patch("hush.net.open_url", side_effect=HTTPError("", 404, "", {}, None)):
            self.assertEqual(system.newest(), {})

    def test_a_changed_installer_is_refused(self):
        with patch("hush.net.open_url", return_value=Reply(release("v99", b"setup"))):
            update = system.newest()
        with patch("hush.net.open_url", return_value=Reply(b"setup")):
            path = system.fetch(update, lambda f: None)
        self.assertEqual(path.read_bytes(), b"setup")
        for body, wanted in ((b"other", update), (b"setup", update | {"sha256": ""})):
            with patch("hush.net.open_url", return_value=Reply(body)), self.assertRaises(ValueError):
                system.fetch(wanted, lambda f: None)


class SoundTests(unittest.TestCase):
    def test_resampler_keeps_speech_and_drops_what_cannot_fit(self):
        for rate in (8000, 44100, 48000, 96000):
            def tone(hertz):
                return 10000 * np.sin(2 * np.pi * hertz * np.arange(rate) / rate)
            whole = audio.Resampler(rate).feed(tone(1000))
            parts = audio.Resampler(rate)
            pieces = np.concatenate([parts.feed(p) for p in np.array_split(tone(1000), 37)])
            self.assertTrue((whole == pieces).all(), rate)
            ideal = 10000 * np.sin(2 * np.pi * 1000 * np.arange(len(whole)) / 16000)
            self.assertLess(np.abs(whole - ideal)[200:-200].max(), 5, rate)
            if rate > 24000:
                self.assertLess(np.abs(audio.Resampler(rate).feed(tone(10000)))[200:-200].max(), 5, rate)

    def test_files_in_other_rates_decode_on_a_worker_thread(self):
        import wave
        from PySide6.QtGui import QGuiApplication
        app = QGuiApplication.instance() or QGuiApplication([])
        path, out = Path(tempfile.mkdtemp()) / "a.wav", []
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(2); wav.setsampwidth(2); wav.setframerate(44100)
            wav.writeframes(np.repeat((8000 * np.sin(np.arange(88200) / 20)).astype("<i2"), 2).tobytes())
        worker = threading.Thread(target=lambda: out.append(audio.decode(path)))
        worker.start()
        worker.join(20)
        self.assertAlmostEqual(len(out[0]) / audio.RATE, 2, places=2)
        self.assertAlmostEqual(float(out[0].max()), 8000 / 32768, places=2)
        path.write_bytes(b"nonsense" * 50)
        with self.assertRaises(ValueError):
            audio.decode(path)
        del app

    def test_parakeet_leaves_other_languages_to_whisper(self):
        with patch.object(speech, "available", lambda: ["parakeet-v3", "whisper-small"]):
            self.assertEqual(speech.suited("parakeet-v3", "id"), ("whisper-small", "id"))
            self.assertEqual(speech.suited("parakeet-v3", "*"), ("whisper-small", "*"))
            self.assertEqual(speech.suited("parakeet-v3", "de"), ("parakeet-v3", "de"))
            self.assertEqual(speech.suited("whisper-small", ""), ("whisper-small", ""))
        with patch.object(speech, "available", lambda: ["parakeet-v3"]):
            self.assertEqual(speech.suited("parakeet-v3", "*"), ("parakeet-v3", ""))
            with self.assertRaises(ValueError):
                speech.suited("parakeet-v3", "id")
