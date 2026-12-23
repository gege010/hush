"""Recording: microphone and computer sound as two aligned 16 kHz tracks."""
import math
from pathlib import Path
import queue
import struct
import sys
import threading
import time

import numpy as np

RATE = 16000
MIC, CALL = "mic", "call"
TRACKS = (MIC, CALL)
LEGACY = {"Mikrofon": MIC, "Peserta": CALL}


def track_kind(path):
    stem = Path(path).stem
    return LEGACY.get(stem, stem if stem in TRACKS else "import")


def tracks(folder):
    """Audio files of a meeting, version 1 names included."""
    found = [p for p in sorted(Path(folder).glob("*")) if p.is_file() and not p.name.startswith(".") and p.suffix != ".json"]
    return sorted(found, key=lambda p: ("mic", "call", "import").index(track_kind(p)))


class WavFile:
    """A mono 16-bit WAV whose header is always valid, so a crash loses nothing already written."""

    def __init__(self, path, rate=RATE):
        self.path, self.rate, self.frames = Path(path), rate, 0
        self.handle = self.path.open("wb+")
        self.lock = threading.Lock()
        self._header()

    def _header(self):
        size = self.frames * 2
        self.handle.seek(0)
        self.handle.write(b"RIFF" + struct.pack("<I", 36 + size) + b"WAVEfmt " +
                          struct.pack("<IHHIIHH", 16, 1, 1, self.rate, self.rate * 2, 2, 16) + b"data" + struct.pack("<I", size))
        self.handle.seek(0, 2)
        self.handle.flush()

    def write(self, samples):
        with self.lock:
            self.handle.write(samples.astype("<i2").tobytes())
            self.frames += len(samples)
            self._header()

    def silence(self, start, end):
        with self.lock:
            first, last = (max(0, min(self.frames, int(t * self.rate))) for t in (start, end))
            self.handle.seek(44 + first * 2)
            self.handle.write(bytes((last - first) * 2))
            self.handle.seek(0, 2)
            self.handle.flush()

    def close(self):
        with self.lock:
            self._header()
            self.handle.close()


def silence_file(path, start, end):
    """Overwrite part of a saved 16-bit WAV with silence. The original sound is gone for good."""
    with open(path, "r+b") as handle:
        if handle.read(12)[8:] != b"WAVE":
            raise ValueError("not_wav")
        width = rate = 0
        while len(head := handle.read(8)) == 8:
            name, size = head[:4], struct.unpack("<I", head[4:])[0]
            if name == b"fmt ":
                fmt = handle.read(size)
                rate, width = struct.unpack("<I", fmt[4:8])[0], struct.unpack("<H", fmt[12:14])[0]
            elif name == b"data":
                origin, total = handle.tell(), size // width
                first, last = (max(0, min(total, int(t * rate))) for t in (start, end))
                handle.seek(origin + first * width)
                handle.write(bytes((last - first) * width))
                return
            else:
                handle.seek(size + size % 2, 1)
    raise ValueError("not_wav")


def decode(path):
    """Any sound or video file as 16 kHz mono floats."""
    import wave
    try:
        with wave.open(str(path), "rb") as wav:
            if wav.getframerate() == RATE and wav.getsampwidth() == 2:          # what Hush records itself
                return np.frombuffer(wav.readframes(wav.getnframes()), "<i2").reshape(-1, wav.getnchannels()).mean(axis=1, dtype=np.float32) / 32768
    except (wave.Error, EOFError):
        pass
    # Everything else goes through the FFmpeg that comes with Qt, so Hush needs no second copy.
    from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer, QUrl
    from PySide6.QtMultimedia import QAudioDecoder, QAudioFormat
    kinds = QAudioFormat.SampleFormat
    kinds = {kinds.UInt8: ("u1", 128, 128), kinds.Int16: ("<i2", 0, 32768), kinds.Int32: ("<i4", 0, 2147483648), kinds.Float: ("<f4", 0, 1)}
    app = QCoreApplication.instance() or QCoreApplication([])
    decoder, loop, parts, resampler = QAudioDecoder(), QEventLoop(), [], [None]
    stalled = QTimer(interval=30000, singleShot=True)

    def take():
        while decoder.bufferAvailable():
            block = decoder.read()          # in the file's own rate: Qt stalls on some MP3 files when asked to resample
            form = block.format()
            kind, zero, full = kinds[form.sampleFormat()]
            sound = np.frombuffer(bytes(block.constData()), kind).reshape(-1, form.channelCount()).mean(axis=1, dtype=np.float64)
            resampler[0] = resampler[0] or Resampler(form.sampleRate())
            parts.append(resampler[0].feed((sound - zero) * (32768 / full)))
        stalled.start()
    decoder.setSource(QUrl.fromLocalFile(str(path)))
    decoder.bufferReady.connect(take)
    for end in (decoder.finished, decoder.error, stalled.timeout):
        end.connect(loop.quit)
    stalled.start()
    decoder.start()
    if decoder.error() == QAudioDecoder.Error.NoError:
        loop.exec()
    take()
    if parts:
        parts.append(resampler[0].feed(np.zeros(resampler[0].half)))
    broken = not parts or decoder.error() != QAudioDecoder.Error.NoError
    decoder.stop()
    del app
    if broken and not any(map(len, parts)):
        raise ValueError("no_audio")
    return np.concatenate(parts).astype(np.float32) / 32768 if parts else np.zeros(0, np.float32)


def import_audio(source, target):
    """Store any audio or video as one 16 kHz track. Returns its length in seconds."""
    samples = decode(source)
    if not len(samples):
        raise ValueError("no_audio")
    wav = WavFile(target)
    for at in range(0, len(samples), RATE * 60):
        wav.write(np.clip(samples[at:at + RATE * 60] * 32767, -32768, 32767))
    wav.close()
    return len(samples) / RATE


def peaks(folder, count=600):
    """A loudness outline of the meeting for the quiet line, 0 to 1."""
    import wave
    lines = []
    for path in tracks(folder):
        try:
            with wave.open(str(path), "rb") as wav:
                if wav.getsampwidth() != 2:
                    continue
                total, channels = wav.getnframes(), wav.getnchannels()
                line = np.zeros(count)
                for i in range(count):
                    wav.setpos(int(i * total / count))
                    block = np.frombuffer(wav.readframes(min(1600, max(1, total // count))), "<i2")[::channels]
                    line[i] = np.sqrt(np.mean((block / 32768.0) ** 2)) if len(block) else 0
                lines.append(line)
        except (wave.Error, EOFError, OSError):
            continue
    if not lines:
        return []
    line = np.max([l[:count] for l in lines], axis=0)
    top = np.percentile(line, 98) or 1
    return [round(float(v), 3) for v in np.clip(line / max(top, 0.01), 0, 1) ** 0.7]


def duration(folder):
    import wave
    longest = 0
    for path in tracks(folder):
        try:
            with wave.open(str(path), "rb") as wav:
                longest = max(longest, wav.getnframes() / wav.getframerate())
        except (wave.Error, EOFError, OSError):
            try:
                longest = max(longest, len(decode(path)) / RATE)
            except Exception:
                continue
    return longest


def microphones():
    import sounddevice as sd
    seen, rows = set(), []
    hosts = sd.query_hostapis()
    default = sd.default.device[0]
    for index, device in enumerate(sd.query_devices()):
        host = hosts[device["hostapi"]]["name"]
        if not device["max_input_channels"] or (sys.platform == "win32" and host != "Windows WASAPI"):
            continue
        name = device["name"]
        if name in seen or "[Loopback]" in name:
            continue
        seen.add(name)
        rows.append({"name": name, "index": index})
    if not rows and default is not None and default >= 0:
        rows.append({"name": sd.query_devices(default)["name"], "index": default})
    return rows


def default_microphone(rows):
    import sounddevice as sd
    if sys.platform == "win32":
        for host in sd.query_hostapis():
            if host["name"] == "Windows WASAPI":
                for row in rows:
                    if row["index"] == host["default_input_device"]:
                        return row
    for row in rows:
        if row["index"] == sd.default.device[0]:
            return row
    return rows[0] if rows else None


def speakers():
    """Outputs whose sound can be recorded. On macOS that is a virtual input such as BlackHole."""
    if sys.platform == "win32":
        import pyaudiowpatch as pa
        with pa.PyAudio() as api:
            rows = [{"name": d["name"].replace(" [Loopback]", ""), "index": d["index"]} for d in api.get_loopback_device_info_generator()]
            try:
                current = api.get_default_wasapi_loopback()["index"]
            except (OSError, LookupError):
                current = None
        return sorted(rows, key=lambda r: r["index"] != current)
    words = ("blackhole", "loopback", "monitor", "soundflower", "vb-cable")
    return [r for r in microphones() if any(w in r["name"].lower() for w in words)]


class Resampler:
    """Streams 16-bit sound from any rate to 16 kHz: a windowed sinc, looked up by phase."""

    def __init__(self, rate):
        shared = math.gcd(rate, RATE)
        self.up, self.down, self.count = RATE // shared, rate // shared, 0
        cut = min(1.0, RATE / rate) * 0.94
        self.half = int(np.ceil(20 / cut))
        at = np.arange(1 - self.half, self.half + 1) - np.arange(self.up)[:, None] / self.up
        table = np.sinc(at * cut) * (0.5 + 0.5 * np.cos(np.pi * np.clip(at / self.half, -1, 1)))
        self.table = (table / table.sum(axis=1, keepdims=True)).astype(np.float32)
        self.held, self.first = np.zeros(self.half, np.float32), -self.half          # input kept, and the index of its first sample

    def feed(self, samples):
        self.held = np.concatenate((self.held, samples.astype(np.float32)))
        ready = self.first + len(self.held) - self.half          # positions before this have all their neighbours
        stop = max(self.count, -(-ready * self.up // self.down))
        place = np.arange(self.count, stop) * self.down
        if not len(place):
            return np.zeros(0, "<i2")
        windows = np.lib.stride_tricks.sliding_window_view(self.held, 2 * self.half)
        out = np.einsum("ij,ij->i", windows[place // self.up + 1 - self.half - self.first], self.table[place % self.up])
        self.count = stop
        drop = stop * self.down // self.up + 1 - self.half - self.first
        self.held, self.first = self.held[drop:], self.first + drop
        return np.clip(np.rint(out), -32768, 32767).astype("<i2")


class Track:
    """Resamples one device to 16 kHz and keeps it on the meeting clock."""

    def __init__(self, recorder, label, rate, channels):
        self.recorder, self.label, self.rate, self.channels = recorder, label, rate, channels
        self.wav = WavFile(recorder.folder / f"{label}.wav")
        self.resampler = Resampler(rate)
        self.level = 0.0

    def feed(self, data):
        self.recorder.inbox.put((self, data, time.monotonic()))

    def process(self, data, arrived):
        rec = self.recorder
        if rec.paused:
            self.level = 0.0
            return
        samples = np.frombuffer(data, "<i2").reshape(-1, self.channels)
        block = self.resampler.feed(samples.mean(axis=1))
        if not len(block):
            return
        # Loopback devices stop calling back while nothing plays. Fill the hole so both tracks share one clock.
        behind = int(rec.clock(arrived) * RATE) - self.wav.frames - len(block)
        if behind > RATE * 0.4:
            self.pad(behind)
        if rec.off_record or self.wav.frames < rec.mute_until * RATE:
            block = np.zeros_like(block)
        self.level = float(np.sqrt(np.mean((block / 32768.0) ** 2))) if len(block) else 0.0
        self.write(block)

    def pad(self, frames):
        while frames > 0:
            size = min(frames, RATE * 30)
            self.write(np.zeros(size, "<i2"))
            frames -= size

    def write(self, block):
        start = self.wav.frames / RATE
        self.wav.write(block)
        if self.recorder.listener:
            self.recorder.listener(self.label, start, block)


class Recorder:
    """listener(label, start_seconds, int16_samples) receives everything that is written."""

    def __init__(self, folder, listener=None):
        self.folder, self.listener = Path(folder), listener
        self.inbox, self.tracks, self.streams = queue.Queue(), {}, []
        self.api = None
        self.paused = self.off_record = False
        self.overflows = 0
        self.began = self.held = 0.0
        self.pause_began = None
        self.off_began = None
        self.quiet = []
        self.mute_until = 0.0      # sound still in the inbox when the user hushed the last seconds
        self.writer = None

    def clock(self, now=None):
        """Seconds of meeting so far, pauses excluded."""
        if not self.began:
            return 0.0
        now = now or time.monotonic()
        if self.pause_began:
            now = min(now, self.pause_began)
        return max(0.0, now - self.began - self.held)

    def start(self, mic=None, speaker=None):
        if mic is None and speaker is None:
            raise ValueError("no_source")
        self.began = time.monotonic()
        self.writer = threading.Thread(target=self._drain, daemon=True)
        self.writer.start()
        try:
            if mic is not None:
                self._open_input(mic, MIC)
            if speaker is not None:
                self._open_loopback(speaker) if sys.platform == "win32" else self._open_input(speaker, CALL)
        except Exception:
            self.stop()
            raise

    def _open_input(self, index, label):
        import sounddevice as sd
        info = sd.query_devices(index)
        channels, rate = min(2, info["max_input_channels"]), int(info["default_samplerate"])
        track = self.tracks[label] = Track(self, label, rate, channels)

        def callback(data, frames, timing, status):
            if status.input_overflow:
                self.overflows += 1
            track.feed(bytes(data))
        stream = sd.RawInputStream(device=index, channels=channels, samplerate=rate, dtype="int16",
                                   blocksize=rate // 20, callback=callback)
        self.streams.append(stream)
        stream.start()

    def _open_loopback(self, index):
        import pyaudiowpatch as pa
        self.api = pa.PyAudio()
        info = self.api.get_device_info_by_index(index)
        channels, rate = int(info["maxInputChannels"]), int(info["defaultSampleRate"])
        track = self.tracks[CALL] = Track(self, CALL, rate, channels)

        def callback(data, frames, timing, status):
            track.feed(data)
            return None, pa.paContinue
        self.streams.append(self.api.open(format=pa.paInt16, channels=channels, rate=rate, input=True,
                                          input_device_index=index, frames_per_buffer=rate // 20, stream_callback=callback))

    def _drain(self):
        while (item := self.inbox.get()) is not None:
            track, data, arrived = item
            try:
                track.process(data, arrived)
            except Exception:
                self.overflows += 1

    def level(self):
        return max((t.level for t in self.tracks.values()), default=0.0)

    def pause(self, on):
        if on and not self.paused:
            self.paused, self.pause_began = True, time.monotonic()
        elif not on and self.paused:
            self.held += time.monotonic() - self.pause_began
            self.paused, self.pause_began = False, None

    def go_off_record(self, on):
        """While off the record, silence is written instead of sound."""
        if on and not self.off_record:
            self.off_record, self.off_began = True, self.clock()
        elif not on and self.off_record:
            self.off_record = False
            self.quiet.append((self.off_began, self.clock()))
            self.off_began = None

    def hush_back(self, length=30):
        """Erase the last seconds that were already written."""
        end = self.clock()
        start = max(0.0, end - length)
        self.mute_until = end
        for track in self.tracks.values():
            track.wav.silence(start, end)
        self.quiet.append((start, end))
        return start, end

    def stop(self):
        self.go_off_record(False)
        final = self.clock()
        for stream in self.streams:
            try:
                stream.close()
            except Exception:
                pass
        self.streams.clear()
        if self.api:
            self.api.terminate()
            self.api = None
        if self.writer:
            self.inbox.put(None)
            self.writer.join(20)
            self.writer = None
        for track in self.tracks.values():
            missing = int(final * RATE) - track.wav.frames
            if missing > 0:
                track.pad(missing)
            track.wav.close()
        return final
