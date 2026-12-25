"""Recording: microphone and computer sound as two aligned 16 kHz tracks."""
import json
import math
import os
from pathlib import Path
import queue
import struct
import subprocess
import sys
import threading
import time

import numpy as np

RATE = 16000
LINUX = sys.platform.startswith("linux")
MIC, CALL = "mic", "call"
TRACKS = (MIC, CALL)
LEGACY = {"Mikrofon": MIC, "Peserta": CALL}
SOUNDS = set(".wav .mp3 .m4a .mp4 .mov .mkv .ogg .opus .flac .webm .aac .wma".split())
GONE = ".gone"          # the sound of this meeting is deleted, only a player still holds a file


def track_kind(path):
    stem = Path(path).stem
    return LEGACY.get(stem, stem if stem in TRACKS else "import")


def _files(folder):
    return [p for p in sorted(Path(folder).glob("*")) if p.suffix.lower() in SOUNDS and not p.name.startswith(".") and p.is_file()]


def tracks(folder):
    """Audio files of a meeting, version 1 names included. Anything else the user put in the folder is not a track."""
    if (Path(folder) / GONE).exists():
        return []
    return sorted(_files(folder), key=lambda p: ("mic", "call", "import").index(track_kind(p)))


def drop(folder):
    """Delete the sound of a meeting. A player may still hold a file: then it counts as gone and the next call tries again.
    Returns True when nothing is left."""
    mark, left = Path(folder) / GONE, False
    if not _files(folder):
        mark.unlink(missing_ok=True)
        return True
    mark.touch()
    for path in _files(folder):
        try:
            path.unlink()
        except OSError:
            left = True
    if not left:
        mark.unlink(missing_ok=True)
    return not left


def begins(folder):
    """Seconds until the first sound. Where a recording went on after its earlier sound was deleted, the file starts with silence."""
    first = None
    for path in tracks(folder):
        if track_kind(path) not in TRACKS:
            return 0.0
        samples, at = sound(path), 0
        while at < len(samples) and not (some := np.flatnonzero(samples[at:at + RATE * 60])).size:
            at += RATE * 60
        here = at + int(some[0]) if at < len(samples) else len(samples)
        first = here if first is None else min(first, here)
    return (first or 0) / RATE


class WavFile:
    """A mono 16-bit WAV whose header is always valid, so a crash loses nothing already written."""

    def __init__(self, path, rate=RATE):
        self.path, self.rate, self.frames = Path(path), rate, 0
        self.handle = self.path.open("wb+", buffering=0)
        self.lock = threading.Lock()
        self._header()

    @classmethod
    def again(cls, path):
        """Go on at the end of a file that Hush recorded earlier."""
        wav = cls.__new__(cls)
        wav.path, wav.lock = Path(path), threading.Lock()
        wav.handle = wav.path.open("rb+", buffering=0)
        try:
            wav.rate, channels, width, origin, wav.frames = _layout(wav.handle)
        except ValueError:
            wav.handle.close()
            raise
        if (wav.rate, channels, width, origin) != (RATE, 1, 2, 44):
            wav.handle.close()
            raise ValueError("not_wav")
        wav.handle.truncate(44 + wav.frames * 2)
        wav._header()
        return wav

    def _header(self):
        size = self.frames * 2
        self.handle.seek(0)
        self.handle.write(b"RIFF" + struct.pack("<I", 36 + size) + b"WAVEfmt " +
                          struct.pack("<IHHIIHH", 16, 1, 1, self.rate, self.rate * 2, 2, 16) + b"data" + struct.pack("<I", size))

    def write(self, samples):
        """Raises OSError when the disk is full. What was written before stays whole, and writing may go on later."""
        data = samples.astype("<i2").tobytes()
        with self.lock:
            self.handle.seek(44 + self.frames * 2)
            if self.handle.write(data) != len(data):
                raise OSError(28, "disk full")
            self.frames += len(samples)
            self._header()

    def silence(self, start, end):
        with self.lock:
            first, last = (max(0, min(self.frames, int(t * self.rate))) for t in (start, end))
            self.handle.seek(44 + first * 2)
            self.handle.write(bytes((last - first) * 2))

    def close(self):
        with self.lock:
            try:
                self._header()
            finally:
                self.handle.close()


def _layout(handle):
    """(rate, channels, bytes per frame, first byte, frames) of a WAV file."""
    if handle.read(12)[8:] != b"WAVE":
        raise ValueError("not_wav")
    rate = channels = width = 0
    while len(head := handle.read(8)) == 8:
        name, size = head[:4], struct.unpack("<I", head[4:])[0]
        if name == b"fmt ":
            fmt = handle.read(size)
            channels, rate, width = struct.unpack("<H", fmt[2:4])[0], struct.unpack("<I", fmt[4:8])[0], struct.unpack("<H", fmt[12:14])[0]
        elif name == b"data" and width:
            origin = handle.tell()
            return rate, channels, width, origin, min(size, handle.seek(0, 2) - origin) // width
        else:
            handle.seek(size + size % 2, 1)
    raise ValueError("not_wav")


def silence_file(path, start, end):
    """Overwrite part of a saved WAV with silence. The original sound is gone for good."""
    with open(path, "r+b") as handle:
        rate, _, width, origin, total = _layout(handle)
        first, last = (max(0, min(total, int(t * rate))) for t in (start, end))
        handle.seek(origin + first * width)
        handle.write(bytes((last - first) * width))


def floats(samples):
    return samples.astype(np.float32) / 32768 if samples.dtype == np.int16 else samples


def sound(path):
    """16-bit samples at 16 kHz. What Hush recorded itself stays on disk until a part is used, so length costs no memory."""
    with open(path, "rb") as handle:
        try:
            rate, channels, width, origin, frames = _layout(handle)
        except ValueError:
            frames = 0
    if frames and (rate, channels, width) == (RATE, 1, 2):
        return np.memmap(path, "<i2", "r", origin, (frames,))
    parts = []
    _read(path, parts.append)
    return np.concatenate(parts)


def decode(path):
    """Any sound or video file as 16 kHz mono floats."""
    return floats(sound(path))


def _read(path, take_block, cancelled=lambda: False):
    """Decode any file piece by piece into 16 kHz mono 16-bit blocks. InterruptedError when cancelled."""
    # Everything else goes through the FFmpeg that comes with Qt, so Hush needs no second copy.
    from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer, QUrl
    from PySide6.QtMultimedia import QAudioDecoder, QAudioFormat
    kinds = QAudioFormat.SampleFormat
    kinds = {kinds.UInt8: ("u1", 128, 128), kinds.Int16: ("<i2", 0, 32768), kinds.Int32: ("<i4", 0, 2147483648), kinds.Float: ("<f4", 0, 1)}
    app = QCoreApplication.instance() or QCoreApplication([])
    decoder, loop, resampler, count, trouble = QAudioDecoder(), QEventLoop(), [None], [0], []
    stalled = QTimer(interval=30000, singleShot=True)

    def give(block):
        count[0] += len(block)
        take_block(block)

    def take():
        try:          # Qt swallows what goes wrong in here
            if cancelled():
                raise InterruptedError
            unpack()
        except Exception as exc:
            trouble.append(exc)
            loop.quit()

    def unpack():
        while not trouble and decoder.bufferAvailable():
            block = decoder.read()          # in the file's own rate: Qt stalls on some MP3 files when asked to resample
            form = block.format()
            kind, zero, full = kinds[form.sampleFormat()]
            wave_ = np.frombuffer(bytes(block.constData()), kind).reshape(-1, form.channelCount()).mean(axis=1, dtype=np.float64)
            resampler[0] = resampler[0] or Resampler(form.sampleRate())
            give(resampler[0].feed((wave_ - zero) * (32768 / full)))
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
    if trouble:
        decoder.stop()
        raise trouble[0]
    if resampler[0]:
        give(resampler[0].feed(np.zeros(resampler[0].half)))
    decoder.stop()
    del app
    if not count[0]:
        raise ValueError("no_audio")


def import_audio(source, target, cancelled=lambda: False):
    """Store any audio or video as one 16 kHz track. Returns its length in seconds. The file appears only when it is whole."""
    target = Path(target)
    part = target.with_name("." + target.name)
    wav = WavFile(part)
    try:
        try:
            _read(source, wav.write, cancelled)
        finally:
            wav.close()
        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)
    return wav.frames / RATE


def pieces(samples, length=600, search=60):
    """(first, last) sample of parts of about ten minutes, cut where it is quietest, so long meetings fit in memory."""
    at, step = 0, RATE // 2
    while len(samples) - at > (length + search) * RATE:
        area = floats(samples[at + (length - search) * RATE:at + length * RATE])
        loud = np.square(area[:len(area) // step * step]).reshape(-1, step).mean(axis=1)
        end = at + (length - search) * RATE + int(np.argmin(loud)) * step + step // 2
        yield at, end
        at = end
    if len(samples) > at:
        yield at, len(samples)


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


class PulseStream:
    """Linux: one source of PulseAudio or PipeWire, already at 16 kHz mono. Monitors carry what the speaker plays."""

    def __init__(self, source, on_block):
        self.process = subprocess.Popen(["parec", "-d", source, "--format=s16le", f"--rate={RATE}", "--channels=1", "--latency-msec=50", "--client-name=Hush"],
                                        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.reader = threading.Thread(target=self._read, args=(on_block,), daemon=True)
        self.reader.start()

    def _read(self, on_block):
        while block := self.process.stdout.read(RATE // 20 * 2):
            on_block(block[:len(block) // 2 * 2])

    def close(self):
        self.process.terminate()
        self.process.wait(3)
        self.reader.join(3)


def pulse(*question):
    """An answer of pactl as data, or None where there is no PulseAudio or PipeWire."""
    if not LINUX:
        return None
    try:
        done = subprocess.run(["pactl", "-f", "json", *question], capture_output=True, encoding="utf-8", timeout=5, env={**os.environ, "LC_ALL": "C.UTF-8"})
        return json.loads(done.stdout) if done.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def _pulse_sources(monitors):
    """Sources by their readable name, the default one first."""
    rows, about = pulse("list", "sources"), pulse("info") or {}
    if rows is None:
        return []
    usual = about.get("default_sink_name", "") + ".monitor" if monitors else about.get("default_source_name", "")
    found = [{"name": r["description"].removeprefix("Monitor of "), "index": r["name"]} for r in rows if r["name"].endswith(".monitor") == monitors]
    return sorted(found, key=lambda r: r["index"] != usual)


def rescan():
    """PortAudio lists devices once, when it starts. Start it again so a headset plugged in later is seen. No stream may be open."""
    if LINUX:
        return
    import sounddevice as sd
    sd._terminate()
    sd._initialize()


def microphones():
    if LINUX:
        return _pulse_sources(False)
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
    if LINUX:
        return rows[0] if rows else None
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
    if LINUX:
        return _pulse_sources(True)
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
        self.recorder, self.label = recorder, label
        path = recorder.folder / f"{label}.wav"
        self.wav = WavFile.again(path) if recorder.first and path.exists() else WavFile(path)
        self.level = 0.0
        self.plug(rate, channels)
        self.pad(int(recorder.first * RATE) - self.wav.frames)          # what is new starts after everything that was there

    def plug(self, rate, channels):
        """Use a device from now on. Sound of the previous one still in the inbox keeps its own rate."""
        self.source = (Resampler(rate), channels)

    def feed(self, data):
        self.recorder.inbox.put((self, self.source, data, time.monotonic()))

    def process(self, source, data, arrived):
        with self.recorder.gate:          # nothing may slip in while the last seconds are being hushed
            self._process(source, data, arrived)

    def _process(self, source, data, arrived):
        rec = self.recorder
        if rec.paused:
            self.level = 0.0
            return
        resampler, channels = source
        block = resampler.feed(np.frombuffer(data, "<i2").reshape(-1, channels).mean(axis=1))
        if not len(block):
            return
        # Loopback devices stop calling back while nothing plays. Fill the hole so both tracks share one clock.
        # No two devices run equally fast either: over hours they drift apart. That is evened out where nobody speaks.
        behind = int(rec.clock(arrived) * RATE) - self.wav.frames - len(block)
        calm = np.abs(block).max() < 100
        if behind > RATE * (0.2 if calm else 0.4):
            self.pad(behind)
        elif calm and behind < RATE * -0.1:
            return
        if rec.off_record or self.wav.frames < rec.mute_until * RATE:
            block = np.zeros_like(block)
        self.level = float(np.sqrt(np.mean((block / 32768.0) ** 2))) if len(block) else 0.0
        rec.heard = rec.heard or self.level > 0.0015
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

    ASLEEP = 20          # seconds without a turn of the writer: the computer slept

    def __init__(self, folder, listener=None, first=0.0, on_wake=None, on_full=None):
        """first: seconds already recorded, when a finished meeting goes on. on_full: the sound cannot be saved, called once."""
        self.folder, self.listener, self.first, self.on_wake, self.on_full = Path(folder), listener, first, on_wake, on_full
        self.gate, self.heard = threading.Lock(), False
        self.inbox, self.tracks, self.streams = queue.Queue(), {}, {}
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
        self.began = time.monotonic() - self.first
        self.writer = threading.Thread(target=self._drain, daemon=True)
        self.writer.start()
        try:
            self._open(mic, speaker)
        except Exception:
            self.stop()
            raise

    def _open(self, mic, speaker):
        if mic is not None:
            self._open_input(mic, MIC)
        if speaker is not None:
            self._open_loopback(speaker) if sys.platform == "win32" else self._open_input(speaker, CALL)

    def _close(self):
        for stream in self.streams.values():
            try:
                stream.close()
            except Exception:
                pass
        self.streams.clear()
        if self.api:
            self.api.terminate()
            self.api = None

    def switch(self, choose):
        """The user plugged in or removed a headset. choose() looks at the devices again and returns (mic, speaker).
        The meeting clock keeps running; the short gap is filled with silence. Returns False when nothing could be opened."""
        self._close()
        rescan()
        mic, speaker = choose()
        for open_, index in ((self._open_input, mic), (self._open_loopback if sys.platform == "win32" else lambda i: self._open_input(i, CALL), speaker)):
            try:
                if index is not None:
                    open_(index)
            except Exception:
                continue
        return bool(self.streams)

    def _track(self, label, rate, channels):
        if label in self.tracks:
            self.tracks[label].plug(rate, channels)
        else:
            self.tracks[label] = Track(self, label, rate, channels)
        return self.tracks[label]

    def _open_input(self, index, label=MIC):
        if LINUX:
            self.streams[label] = PulseStream(index, self._track(label, RATE, 1).feed)
            return
        import sounddevice as sd
        info = sd.query_devices(index)
        channels, rate = min(2, info["max_input_channels"]), int(info["default_samplerate"])
        track = self._track(label, rate, channels)

        def callback(data, frames, timing, status):
            if status.input_overflow:
                self.overflows += 1
            track.feed(bytes(data))
        stream = sd.RawInputStream(device=index, channels=channels, samplerate=rate, dtype="int16",
                                   blocksize=rate // 20, callback=callback)
        self.streams[label] = stream
        stream.start()

    def _open_loopback(self, index):
        import pyaudiowpatch as pa
        self.api = pa.PyAudio()
        info = self.api.get_device_info_by_index(index)
        channels, rate = int(info["maxInputChannels"]), int(info["defaultSampleRate"])
        track = self._track(CALL, rate, channels)

        def callback(data, frames, timing, status):
            track.feed(data)
            return None, pa.paContinue
        self.streams[CALL] = self.api.open(format=pa.paInt16, channels=channels, rate=rate, input=True,
                                           input_device_index=index, frames_per_buffer=rate // 20, stream_callback=callback)

    def _drain(self):
        turn = time.monotonic()
        while True:
            try:
                item = self.inbox.get(timeout=1)
            except queue.Empty:
                item = ()
            last, turn = turn, time.monotonic()
            if turn - last > self.ASLEEP and not self.paused:
                self.held += turn - last          # hours of sleep are not hours of meeting
                if self.on_wake:
                    self.on_wake()
            if item is None:
                return
            if not item:
                continue
            track, source, data, arrived = item
            try:
                track.process(source, data, arrived)
            except OSError:
                self.overflows += 1
                if self.on_full:
                    self.on_full()
                    self.on_full = None
            except Exception:
                self.overflows += 1
            turn = time.monotonic()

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
        with self.gate:
            self._go_off_record(on)

    def _go_off_record(self, on):
        if on and not self.off_record:
            self.off_record, self.off_began = True, self.clock()
        elif not on and self.off_record:
            self.mute_until = self.clock()          # sound still in the inbox was said off the record
            self.off_record = False
            self.quiet.append((self.off_began, self.mute_until))
            self.off_began = None

    def hush_back(self, length=30):
        """Erase the last seconds that were already written."""
        with self.gate:
            end = self.clock()
            start = max(0.0, self.first, end - length)
            self.mute_until = end
            for track in self.tracks.values():
                track.wav.silence(start, max(end, track.wav.frames / RATE))          # a fast device is a little ahead of the clock
            self.quiet.append((start, end))
        return start, end

    def stop(self):
        self.go_off_record(False)
        final = self.clock()
        self._close()
        if self.writer:
            self.inbox.put(None)
            self.writer.join(20)
            self.writer = None
        for track in self.tracks.values():
            try:
                track.pad(int(final * RATE) - track.wav.frames)
            except OSError:          # a full disk: what is there stays
                pass
            try:
                track.wav.close()
            except OSError:
                pass
        return final
