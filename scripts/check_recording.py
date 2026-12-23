"""Record what this computer plays (and one second of microphone level) into a temporary folder that is deleted afterwards.
Usage: python scripts/check_recording.py FILE.wav   (plays the file through the default speaker)"""
from pathlib import Path
import shutil
import sys
import tempfile
import time
import wave

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import sounddevice as sd
from hush import audio, speech

folder = Path(tempfile.mkdtemp())
try:
    mic = audio.default_microphone(audio.microphones())
    print("microphone:", mic and mic["name"])
    rec = audio.Recorder(folder / "mic")
    rec.folder.mkdir()
    rec.start(mic["index"], None)
    time.sleep(1.5)
    rec.stop()
    print(f"microphone delivered {audio.duration(rec.folder):.1f}s, problems {rec.overflows}")

    with wave.open(sys.argv[1]) as wav:
        rate, sound = wav.getframerate(), np.frombuffer(wav.readframes(wav.getframerate() * 20), "<i2")
    speaker = audio.speakers()[0]
    print("speaker:", speaker["name"])
    call = audio.Recorder(folder / "call")
    call.folder.mkdir()
    call.start(None, speaker["index"])
    time.sleep(1)
    sd.play((sound * 0.25).astype("<i2"), rate)
    time.sleep(8)
    call.go_off_record(True)          # the second speaker's line must not be stored
    time.sleep(6)
    call.go_off_record(False)
    time.sleep(7)
    sd.stop()
    clock = call.clock()
    call.stop()
    print(f"clock {clock:.2f}s, file {audio.duration(call.folder):.2f}s, problems {call.overflows}, quiet {call.quiet}")
    for row in speech.transcribe_meeting(call.folder, "whisper-small", {"me": "Me", "them": "Them", "speaker": "Speaker"}, diarize=False):
        print(f"{row['start']:6.1f} {row['speaker']}: {row['text']}")
finally:
    shutil.rmtree(folder)
