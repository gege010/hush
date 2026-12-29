# Hush

Free desktop app that records, transcribes and summarises meetings entirely on the user's computer.
Python 3.11, PySide6 with QML, SQLite. Interface in Indonesian and English. Talk to the owner in Indonesian.

## Rules that never bend

- **Local models only.** No hosted AI, API keys or subscriptions. Notes and Ask run on llama.cpp with open-weight GGUF models.
- **One door to the internet.** Every request goes through `hush/net.py`, which writes it to the ledger shown in Settings, Privacy. Never open a connection elsewhere.
- **Commits and pull requests carry only the owner's name.** No Claude co-author, no "Generated with" line. `.claude/settings.json` and `.githooks/commit-msg` enforce it (`git config core.hooksPath .githooks`).
- **Never touch the real library in tests or scripts.** Set `HUSH_HOME` to a temporary folder. Models may be shared through `HUSH_MODELS`.
- Hushed or off-the-record sound must not survive anywhere: audio, transcript, search, tasks, notes.
- A time shown in notes or an answer must point at a line that exists.

## Commands

```
.venv/Scripts/python -m hush                                   run
.venv/Scripts/python scripts/check.py                          all tests, in parallel (about 10 s)
.venv/Scripts/python -m unittest tests.test_audio              one file
.venv/Scripts/python scripts/check_ai.py                       real model: notes and Ask
.venv/Scripts/python scripts/check_speech.py FILE [final|live] real transcription and speakers
.venv/Scripts/python scripts/check_recording.py FILE           real loopback recording, temporary files only
.venv/Scripts/python scripts/screens.py OUT light id home meeting settings:2   screenshots with sample data (LOOK="room=theatre line=bars" for a look)
.venv/Scripts/python scripts/check_clicks.py PAGE...           the real mouse on every button (touch/PAGE: lines, names, sliders), sample data only
.venv/Scripts/python scripts/icons.py                          rebuild icons from assets/hush.svg
.venv/Scripts/python scripts/readme.py [heads]                every picture in both READMEs, light and dark (heads: only the drawn header)
.venv/Scripts/python -m PyInstaller --noconfirm Hush.spec      build dist/Hush
```

## Map

| File | Job |
| --- | --- |
| `hush/backend.py` | The only object QML talks to (`hush`). Background jobs, settings, meeting life cycle |
| `hush/library.py` | SQLite, search, migration from the earlier app |
| `hush/audio.py` | Recording, off the record, hush back, import, waveform |
| `hush/speech.py`, `voices.py` | Whisper and Parakeet, live captions, echo removal, who spoke |
| `hush/engine.py`, `hardware.py`, `catalog.py` | llama-server life cycle with GPU fallback, model choice, pinned downloads |
| `hush/notes.py`, `ask.py` | Notes as JSON then Markdown, retrieval and checked citations |
| `hush/meetings.py`, `detect.py`, `dictate.py`, `roster.py` | Calendar, call detection, dictation, participant names from `extension/` |
| `hush/system.py` | One running copy, tray exit, start with Windows, updates, problem log |
| `packaging/`, `Hush.spec` | Inno Setup installer and Linux `.deb`, their real install tests `try_setup.ps1` and `try_linux.sh`, the app build |
| `hush/keep.py` | Backup and restore in one file, Markdown copies in the user's folder |
| `hush/export.py`, `share.py` | DOCX, PDF, MD, SRT; webhook, CLI, MCP server |
| `hush/strings.py` | Every word in the interface, both languages |
| `hush/qml/` | Interface. Tokens live in `Theme.qml`, color rooms in `rooms.js`; rules in `docs/DESIGN.md`. `Main.qml` draws the window frame, `Command.qml` the command bar, `QuietLine.qml` the line, `Print.qml` the voice print |

## Working here

1. Read the module you are changing; keep code short and plain. Add a dependency only when the standard library cannot do it.
2. A new string goes into `strings.py` in both languages. A new color goes into `rooms.js` or `Theme.qml`, not a component. Text sizes use `Theme.px(n)`.
3. Changed behaviour gets a test. Changed interface gets a screenshot in light and dark that you actually look at, and `check_clicks.py` on its page: made-up clicks (`QTest`) miss faults a person meets at once.
4. Run `scripts/check.py` before every commit. Touching prompts or the engine also needs `check_ai.py`; touching speech needs `check_speech.py`.
5. A new schema step in `library.py` must upgrade old libraries and keep a backup.

## Traps

- NVIDIA drivers can drop the Vulkan device when cooperative matrices are on, so `engine.py` turns them off and falls back GPU, smaller GPU batch, then processor.
- Windows loopback stops delivering while nothing plays; `Track.process` pads the gap so times stay right.
- The audio library lists devices once. `audio.rescan()` looks again, and `Recorder.switch` moves a running recording to another headset without losing the clock.
- Linux records with `parec` and lists with `pactl`; `scripts/check_linux.py` proves it on GitHub, not here.
- Never read a whole recording into memory: `audio.sound` maps the file and `speech.transcribe_long` works in parts of about ten minutes.
- The search index finds rows by number: a transcript line has its own id, a meeting's notes have minus `meetings.number`.
- Never switch on `secure-delete` in the search index: SQLite 3.42, which comes with Python 3.11, breaks the index with it. `library._tidy` rewrites the index after hushing and erasing instead.
- Whisper segment times stretch over skipped silence. Use word times.
- Clickable things are `T.AbstractButton`, or a `TapHandler` with `ReleaseWithinBounds`. The default policy drops a click when the pointer drifts 10 px, which touchpads do. Scroll areas have `acceptedButtons: Qt.NoButton` for the same reason.
- `Main.qml` keeps the way back in `trail` and the way forward in `undone`. Change pages through `win.go`, `win.page` or `hush.open` and both follow by themselves.
- With Hush's window flags Qt on Windows sends every real click twice (once from `WM_NCHITTEST`). `OnePress` in `app.py` answers that question itself. Without it panels flicker shut and lines stay pressed.
- Open a panel on `onClicked`, never on `onPressed`. A panel ignores presses beside it until the double-click time is over (`settled`).
- Anything that clicks or deletes by itself gets a temporary `HUSH_MODELS` as well: the click check once deleted a real model.
- Moving the window belongs to the empty part of the top bar only. After `startSystemMove` Hush never hears the button go up, so a control inside a drag area loses clicks and stays lit.
- A group of choices has one highlight, `Plate.qml`, that glides to the item. Do not give each row its own background. In the command bar the pointer counts only when its position changed.
- The offscreen platform gives the keyboard to the recording pill. A test that types calls `window.requestActivate()` first.
- In QML a name such as `onLamp` is read as a signal handler. QML errors are silent unless `QT_FORCE_STDERR_LOGGING=1`.
- QML reads a property again before any Python slot of the same signal runs. Lists and the open meeting are cached, so properties use `listsRead` and `meetingRead`, sent after the cache is emptied. In Python keep emitting `changed` and `meetingChanged`.
- A `QMimeData` made in Python crashes when Hush closes. `_to_clipboard` lets Qt make it.
- Thrown-away meetings stay in the table with `binned` set. A new query over meetings must skip them. `since` is where a recording went on; only sound after it is transcribed.
- Whatever a job hands in goes through `_hand_in`, and hushing or erasing calls `_start_over`. A result made from words that were hushed meanwhile is thrown away and made again. A new kind of job needs both.
- `state` in the library says what to do after the next start: `waiting`, `transcribing`, `writing` are picked up by `_resume`. Do not set `ready` when Hush is closing. An import keeps its source in `.source` until the sound is whole.
- A player or another app can hold a file. Delete sound with `audio.drop`, meetings with `lib.delete`; both leave a mark and try again later. Markdown copies that fail wait in `copies.due`.
- `hush.t` is a `QQmlPropertyMap`. A plain dictionary would be copied whole for every word on the screen.
- Say things that cannot wait with `warn` (window and tray), the rest with `say`.
- Markdown copies live outside the library, so everything that hushes, erases or renames must go through `_copy_soon` or `keep.drop_copy`.
- The native title bar is gone on Windows: `Main.qml` sets the window flags and `app.py` (`native_frame`) gives back snapping and round corners. Without `CustomizeWindowHint` Qt draws a second icon and title.
- `QuietLine` redraws about 25 times a second only while it moves. Keep it that way; measure before adding strokes.
- Closing the window only hides it. To end Hush use `QGuiApplication.exit()`: `quit()` asks the window, which refuses.
- In `Main.qml` an `id` wins over a window function with the same name. Write `win.hide()`, not `hide()`.
- `av` and `huggingface_hub` are replaced by empty modules in `speech.py` and are not shipped. Decode with `audio.decode`.
- The version stays 1.0.0. Change `__version__`, tag or publish only when the owner asks for it in words. A tag `vX.Y.Z` starts a release: GitHub builds, installs, updates and uninstalls it for real, then leaves a draft release. The in-app update only sees published releases.
- The library folder is still called `Hush Studio` so people who used the earlier app keep their meetings.

`docs/ROADMAP.md` lists what is next. `.arsip/` is the owner's private archive of the earlier app: ignored by git, never a source to import from.
