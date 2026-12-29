<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/head-dark.svg">
    <img src="docs/head-light.svg" alt="Hush. Meeting notes that never leave your computer.">
  </picture>
</h1>

<p align="center">
  <b>Download for <a href="https://github.com/gege010/hush/releases/latest/download/Hush-Setup.exe">Windows</a>, <a href="https://github.com/gege010/hush/releases/latest/download/Hush-macOS-arm64.dmg">macOS</a> or <a href="https://github.com/gege010/hush/releases/latest/download/Hush-linux-amd64.deb">Linux</a></b>
  &nbsp;&nbsp; <a href="#install">How to install</a>
  &nbsp;&nbsp; <a href="README.id.md">Bahasa Indonesia</a>
</p>

<p align="center">
  <a href="https://github.com/gege010/hush/actions/workflows/check.yml"><img src="https://github.com/gege010/hush/actions/workflows/check.yml/badge.svg?branch=main" alt="Test status"></a>
  <a href="https://github.com/gege010/hush/releases/latest"><img src="https://img.shields.io/github/v/release/gege010/hush?label=release&color=0b6b4b" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/gege010/hush?color=0b6b4b" alt="MIT licence"></a>
</p>

Hush records your meetings, writes down who said what, and turns the conversation into notes and action items. Afterwards you can ask it questions, about one meeting or all of them. Everything runs on your own computer with open-weight models. It is free, with no account, no subscription, no API key and no bot joining your call.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/meeting-dark.webp">
  <img src="docs/meeting-light.webp" alt="A finished meeting in Hush: the voices as a coloured line, notes with linked times on the left, the transcript on the right">
</picture>

## Notes you can check

Local models make mistakes, so Hush shows its work. Every point in the notes links to the minute it came from: click it and hear what was really said. A time that does not match a line in the transcript is removed.

<table>
  <tr>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/record-dark.webp">
        <img src="docs/record-light.webp" alt="Recording a meeting, with Off the record and Hush the last 30 seconds in the bar below">
      </picture>
      <h3>Some things are not for the record</h3>
      Press <b>Off the record</b> and the sound is not stored. Said it already? <b>Hush the last 30 seconds</b> takes it back. Any part of a finished meeting can go too, and it also leaves the transcript, notes, answers and search.
    </td>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/ask-dark.webp">
        <img src="docs/ask-light.webp" alt="The Ask page, with two answers and the minutes they came from">
      </picture>
      <h3>Ask, instead of scrolling</h3>
      Question one meeting, a folder or everything you have recorded. Each answer names its sources and opens them at the right minute. If something was never mentioned, Hush says so.
    </td>
  </tr>
</table>

## What leaves your computer

Your meetings do not. Hush goes online only for the reasons below, and **Settings, Privacy** lists every time it did.

| Reason | When |
| --- | --- |
| Download a model | Once, when you choose it |
| Look for a new version | You can switch this off |
| Read your calendar | Only if you add a calendar link |
| Call your webhook | Only if you set one up. It carries a meeting id, never the content |

## From the first word to the last task

**While you talk**
- Records your microphone and the sound of the call, from any meeting app, with live captions.
- Takes the title and the invited people from your calendar, and offers to record when a call starts.
- Keeps going when you change headsets, and warns you when it hears nothing or the disk is full.
- Go back to a meeting that was not over and record on, with names and corrections kept.

**When you are done**
- Tells speakers apart and shows who spoke how much. With their permission, it recognises a voice next time.
- Understands 100 languages, detected on their own, chosen by you, or mixed in one meeting.
- Correct a misheard word once and it changes in the title, transcript and notes.
- Collects the action items of all meetings in one list, and writes notes in your own style.

**For as long as you keep it**
- Exports to Word, PDF, Markdown, SRT and a web page. Imports audio, video, subtitles and text.
- Keeps a Markdown copy of every meeting in a folder you choose, such as an Obsidian vault.
- Holds deleted meetings for 30 days, and backs up everything to one file.
- Can delete the sound after 7, 30 or 90 days and keep the words.

<details>
<summary><b>Shortcuts</b></summary>
<br>

| Press | To |
| --- | --- |
| `Ctrl+K` | Find a meeting, ask, or run any action |
| `Ctrl+F` | Find a word in the transcript |
| `Ctrl+Alt+Shift+R` | Start or finish a recording, from any app (Windows) |
| `Ctrl+Alt+Shift+O` | Go off the record, from any app (Windows) |
| `Ctrl+Alt+Shift+H` | Hush the last 30 seconds, from any app (Windows) |
| `Ctrl+Alt+Space` | Dictate into any app, or the next free shortcut (Windows) |

</details>

## Six rooms, by day and by night

![Six colour themes: Reading room, Observatory, Snowfall, Theatre, Gallery and Harbour](docs/rooms.webp)

Pick a room, slide its lamp to any colour, and choose how the line is drawn and how your notes are set. The line on the home page is a string: touch it.

## Install

| | Download | Then |
| --- | --- | --- |
| **Windows** 10 or 11, 64-bit | [Hush-Setup.exe](https://github.com/gege010/hush/releases/latest/download/Hush-Setup.exe), 76 MB | Open it. No administrator needed, and Hush can update itself later |
| **macOS**, Apple silicon | [Hush-macOS-arm64.dmg](https://github.com/gege010/hush/releases/latest/download/Hush-macOS-arm64.dmg), 114 MB | Drag Hush to Applications, then right-click it and choose **Open** |
| **Linux**, Ubuntu 22.04 or Debian 12 and newer | [Hush-linux-amd64.deb](https://github.com/gege010/hush/releases/latest/download/Hush-linux-amd64.deb), 124 MB | `sudo apt install ./Hush-linux-amd64.deb` |

On first start Hush looks at your hardware, suggests models that fit, and downloads them once. After that it works offline.

> [!NOTE]
> The app is not signed yet, so Windows may show a blue notice. Choose **More info**, then **Run anyway**.
>
> The macOS version has not been tried on a physical Mac, and needs a virtual audio device to record the sound of a call. Dictation, shortcuts from any app and in-app updates are for Windows for now. Calls are noticed on Windows and Linux.

| | Minimum | Comfortable |
| --- | --- | --- |
| Memory | 8 GB | 16 GB |
| Disk | 2.5 GB | 5 GB |
| Graphics | Not needed | Any Vulkan GPU with 4 GB or more |

Tell people before you record them. Laws differ, and asking is polite.

## Under the hood

<details>
<summary><b>Models and speed</b></summary>
<br>

| Job | Choices |
| --- | --- |
| Notes and Ask | Qwen3 1.7B, Gemma 4 E2B, Qwen3 4B, Gemma 4 E4B (Apache-2.0), run by [llama.cpp](https://github.com/ggml-org/llama.cpp) |
| Transcription, 100 languages | Whisper Base, Small, Large v3 Turbo (MIT), run by [faster-whisper](https://github.com/SYSTRAN/faster-whisper) |
| Fast transcription, 25 European languages | [Parakeet v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) by NVIDIA (CC-BY-4.0), run by sherpa-onnx. Other languages go to Whisper on their own |
| Speakers | pyannote segmentation 3.0 and CAM++, run by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) |

Downloads are pinned to an exact version, and large files are verified with SHA-256.

On a laptop with a Ryzen 5 7535HS and an RTX 4050, notes for a short sample meeting took about 13 seconds and answers less than a second with Gemma 4 E2B. On the processor, Whisper Small transcribed a 40 second sample at about 8 times real time and Parakeet at about 18 times.

</details>

<details>
<summary><b>Use it from other tools</b> (MCP, command line, webhook)</summary>
<br>

Add Hush to any MCP client. It can only read, unless you allow changes:

```json
{"mcpServers": {"hush": {"command": "C:\\path\\to\\Hush.exe", "args": ["--share", "mcp"]}}}
```

`Hush.exe --record` and `Hush.exe --finish` start and end a recording, for a script or a key on your desk. A link on a web page can open a meeting, but it can never start a recording.

From source, use `python -m hush.share mcp`, `python -m hush.share search "launch date"`, or `python -m hush.share backup Hush.zip` for a backup on a schedule of your own.

</details>

<details>
<summary><b>Run or build it from source</b></summary>
<br>

With Python 3.11 on Windows:

```powershell
git clone https://github.com/gege010/hush
cd hush
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m hush
```

To build the app, run `pip install pyinstaller`, then `python -m PyInstaller --noconfirm Hush.spec`. With [Inno Setup](https://jrsoftware.org/isinfo.php), `iscc packaging\Hush.iss` turns it into the installer.

</details>

## Contributing

`python scripts/check.py` runs the tests. [CLAUDE.md](CLAUDE.md) explains how the code is laid out, [docs/DESIGN.md](docs/DESIGN.md) how the interface should feel, and [docs/ROADMAP.md](docs/ROADMAP.md) what comes next. Found a problem? [Open an issue](https://github.com/gege010/hush/issues).

Hush is [MIT licensed](LICENSE). The Instrument Sans typeface is under the [SIL Open Font License](assets/instrumentsans-OFL.txt).
