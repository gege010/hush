"""Record a tone through PulseAudio or PipeWire, as a call would be. Used by packaging/try_linux.sh."""
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from hush import audio, detect

mics, outs = audio.microphones(), audio.speakers()
print("microphones", mics, "speakers", outs)
assert mics[0]["name"] == "Desk" and outs[0]["name"] == "Room", "the default devices come first"
folder = Path(tempfile.mkdtemp())
wav = audio.WavFile(folder / "tone")
wav.write(np.sin(np.arange(audio.RATE * 3) * 2 * np.pi * 440 / audio.RATE) * 9000)
wav.close()
(folder / "meeting").mkdir()
rec = audio.Recorder(folder / "meeting")
rec.start(mics[0]["index"], outs[0]["index"])
time.sleep(1)
assert "Hush" not in detect.apps_using_microphone() and "parec" not in detect.apps_using_microphone(), detect.apps_using_microphone()
player = subprocess.Popen(["paplay", "--file-format=wav", str(folder / "tone")])
time.sleep(1)
assert rec.switch(lambda: (mics[0]["index"], outs[0]["index"])), "switching devices"
player.wait(10)
time.sleep(0.5)
length = rec.stop()
for path in audio.tracks(folder / "meeting"):
    data = np.array(audio.sound(path), float)
    loud = data[np.abs(data) > 500]
    pitch = np.argmax(np.abs(np.fft.rfft(data[int(3 * audio.RATE):int(3.5 * audio.RATE)]))) * 2
    print(path.name, f"{len(data) / audio.RATE:.2f}s of {length:.2f}s, loudest {np.abs(data).max():.0f}, pitch {pitch} Hz")
    assert abs(len(data) / audio.RATE - length) < 0.3 and len(loud) > audio.RATE and abs(pitch - 440) < 6
other = subprocess.Popen(["parec", "-d", mics[0]["index"], "--client-name=zoom"], stdout=subprocess.DEVNULL)
time.sleep(1)
print("listening now:", detect.apps_using_microphone())
other.terminate()
print("ok   Linux recording")
