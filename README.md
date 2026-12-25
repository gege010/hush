<p align="center"><img src="assets/hush.svg" width="84" alt=""></p>
<h1 align="center">Hush</h1>
<p align="center">Meeting notes that never leave your computer.<br><a href="README.id.md">Bahasa Indonesia</a></p>

![Hush at rest: the line, the record button and recent meetings as covers](docs/home.png)

Hush records your meetings, writes the transcript, tells speakers apart, and turns the conversation into notes and action items. You can then ask questions about one meeting or all of them. Everything runs on your own computer with open-weight models. There is no account, no subscription, no API key and no bot joining your call.

![The Hush meeting page](docs/meeting.png)

## What it does

- **Records both sides.** Your microphone and the sound of the call, from any meeting app.
- **Notes you can check.** Each point links to the minute it came from. Hush removes a time that does not match a real line.
- **Ask.** Question one meeting, a folder, or everything. Answers show their sources, and Hush says so when something was not mentioned.
- **Off the record.** One press and the sound is not stored. Another button erases the last 30 seconds. You can also hush any part of a finished meeting, from the audio, transcript and search.
- **A visible network ledger.** Settings lists each time Hush used the internet and why. Meeting content is never sent.
- **Speakers.** Hush separates voices, lets you name them, shows who spoke how much, and can follow one voice at a time.
- **100 languages,** detected on their own, chosen by you, or mixed in one meeting. Transcribe again with another model, language or number of speakers.
- **Mark a moment** while you listen, and jump back to it later.
- **Your own note styles,** next to the built-in ones.
- **Action items** from all meetings in one list.
- **It learns.** Name a speaker and, with their permission, Hush recognises that voice in later meetings. Correct a misheard word once and it changes in the title, transcript and notes, and is added to your vocabulary.
- **Erased means erased.** What you hush or delete for good also leaves the notes, answers, search index and Hush's own safety copies. Only backup files you made yourself keep what they had.
- **Nothing lost by accident.** A deleted meeting waits 30 days in the bin. One file backs up everything and brings it back on another computer.
- **The meeting was not over?** Record on in the same meeting. Voices keep their names and your corrections stay. If the computer sleeps, the recording picks up when it wakes.
- **A transcript that reads well.** "Um" and words said twice are hidden, never lost. Find any word with `Ctrl+F`, and give a single line to the right person.
- **Your notes, your folder.** Hush can keep a Markdown file of every meeting in a folder you choose, such as an Obsidian vault.
- **Shortcuts from any app** (Windows): start or finish with `Ctrl+Alt+Shift+R`, go off the record with `O`, hush the last 30 seconds with `H`. Hush can also hide itself while you share your screen.
- **Keeps up with you.** Change headsets in the middle of a call and the recording goes on. Recordings can be deleted by themselves after 7, 30 or 90 days, while the words stay.
- **Live captions, calendar, call detection and dictation** into any app with Ctrl+Alt+Space, or the next free shortcut (Windows).
- **It speaks up in time.** Hush warns you while you record when it hears nothing, when the disk is full, or when the microphone is gone, also when another window is in front.
- **Your calendar does the typing.** A recording takes the title and the invited people of the meeting that is planned now, and Hush reminds you when it starts.
- **Stays out of the way.** Close the window and Hush waits near the clock, ready to offer a recording when a call starts. You can switch that off.
- **Import** audio, video, subtitles and text. **Export** to Word, PDF, Markdown, SRT and a web page that opens anywhere.
- **Works with your tools** through a local MCP server (read only unless you allow changes), a command line, links that open a meeting, and a signed webhook that carries only a meeting id.

## Make it yours

![Six rooms](docs/rooms.png)

Six rooms, each with a day and a night. Slide the lamp to any colour, choose how the line is drawn, the typeface and size of your notes, and a wide or slim sidebar. Touch the line on the home page: it is a string.

Everything is one shortcut away: `Ctrl+K` opens the command bar to find a meeting, ask a question or run an action.

## Install

**Windows:** download `Hush-Setup.exe` (72 MB) from the [latest release](https://github.com/gege010/hush/releases/latest) and open it. It needs no administrator, adds Hush to the Start menu, and keeps itself up to date after that. The app is not signed yet, so Windows may show a blue notice: choose **More info**, then **Run anyway**.

**macOS (Apple silicon):** when the [latest release](https://github.com/gege010/hush/releases/latest) has a `Hush-macOS-arm64.dmg`, open it and drag Hush to Applications. The first time, right-click Hush and choose **Open**.

**Linux (Ubuntu 22.04 or newer, Debian 12 or newer):** download `Hush-linux-amd64.deb` and run `sudo apt install ./Hush-linux-amd64.deb`. Hush records the microphone and the call through PulseAudio or PipeWire, with nothing else to set up. Dictation and in-app updates are for Windows only for now.

On first start Hush looks at your hardware, suggests models that fit, and downloads them once. After that it works offline. Uninstalling asks before it removes the models, and never touches your meetings.

## Requirements

| | Minimum | Comfortable |
| --- | --- | --- |
| System | Windows 10 64-bit, or Ubuntu 22.04 | Windows 11 |
| Memory | 8 GB | 16 GB |
| Disk | 2.5 GB | 5 GB |
| Graphics | Not needed | Any Vulkan GPU with 4 GB or more |

The code also has macOS (Apple silicon) support, but it has not been tried on a real Mac yet. macOS needs a virtual audio device to record the sound of a call.

## Run from source

With Python 3.11:

```powershell
git clone https://github.com/gege010/hush
cd hush
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m hush
```

To build the app: `pip install pyinstaller`, then `python -m PyInstaller --noconfirm Hush.spec`. With [Inno Setup](https://jrsoftware.org/isinfo.php), `iscc packaging\Hush.iss` turns it into the installer.

## Models

| Job | Choices |
| --- | --- |
| Notes and Ask | Qwen3 1.7B, Gemma 4 E2B, Qwen3 4B, Gemma 4 E4B (Apache-2.0), run by [llama.cpp](https://github.com/ggml-org/llama.cpp) |
| Fast transcription, 25 European languages | [Parakeet v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) by NVIDIA (CC-BY-4.0), run by sherpa-onnx. Other languages go to Whisper on their own |
| Transcription, 100 languages | Whisper Base, Small, Large v3 Turbo (MIT), run by [faster-whisper](https://github.com/SYSTRAN/faster-whisper) |
| Speakers | pyannote segmentation 3.0 and CAM++, run by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) |

Downloads are pinned to an exact version, and large files are verified with SHA-256.

On a laptop with a Ryzen 5 7535HS and an RTX 4050, notes for a short sample meeting took about 13 seconds and answers less than a second with Gemma 4 E2B. On the processor, Whisper Small transcribed a 40 second sample at about 8 times real time and Parakeet at about 18 times.

## Use it from other tools

Add Hush to any MCP client:

```json
{"mcpServers": {"hush": {"command": "C:\\path\\to\\Hush.exe", "args": ["--share", "mcp"]}}}
```

From source, use `python -m hush.share mcp`, `python -m hush.share search "launch date"`, or `python -m hush.share backup Hush.zip` for a backup on a schedule of your own.

`Hush.exe --record` and `Hush.exe --finish` start and end a recording, for a script or a key on your desk. A link on a web page can open a meeting, but it can never start a recording.

## Good to know

Tell people before you record them. Laws differ, and asking is polite. Local models make mistakes, so check important points against the linked minute.

## Contributing

`python scripts/check.py` runs the tests. [CLAUDE.md](CLAUDE.md) explains how the code is laid out, [docs/DESIGN.md](docs/DESIGN.md) how the interface should feel, and [docs/ROADMAP.md](docs/ROADMAP.md) what is next.

MIT licensed. The Instrument Sans typeface is under the [SIL Open Font License](assets/instrumentsans-OFL.txt).
