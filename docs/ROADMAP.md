# Roadmap

In version 1:

- Local notes and Ask, checked citations, off the record, hush the last 30 seconds, hush a part of a saved meeting, live captions, speaker separation, action items across meetings, calendar, call detection, dictation, exports, MCP server, signed webhook, participant names, Indonesian and English.
- One frame drawn by Hush, six rooms by day and night, own lamp colour, line styles, reading typefaces and sizes, command bar, meeting covers, marked moments, talk share, one speaker at a time, transcribe again with other choices, 100 languages or a mix, own note styles, web page export, MCP changes with permission, update check.
- Windows installer and macOS disk image, updates from inside the app, tray and start with Windows, Parakeet beside Whisper, problem log, a third less disk space and a faster start.
- Linux package, remembered voices, headset changes while recording, long meetings without filling the memory, erased words gone from every copy, correct a word everywhere, bring back earlier notes, ticked tasks survive a rewrite, recordings that expire, recording that starts by itself.
- A bin, one-file backup and restore, Markdown copies in a folder, recording on in a finished meeting, recordings that survive sleep, shortcuts from any app, hiding from screen shares, find in a transcript, tidy transcripts, one line to another speaker, meeting links, changed dates, and a large library that answers several times faster.
- Titles and people from the calendar with a reminder, warnings when nothing is heard or the disk is full, work that goes on after Hush was closed, hushing while a model works, recording started from a script.

Next, roughly in order:

1. Try a packaged build on a real Mac, including system audio through a virtual device
2. A code signing certificate, so Windows and macOS stop warning
3. Transcription on the GPU
4. Split `backend.py` by job: recording, library, models
