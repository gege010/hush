"""Everything the interface can see and do. QML talks to this object and nothing else."""
from datetime import datetime, timedelta, timezone
import json
import locale
from pathlib import Path
import queue
import re
import shutil
import sqlite3
import sys
import threading
import time

from PySide6.QtCore import QObject, QSettings, QTimer, QUrl, Property, Signal, Slot, Qt
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtQml import QQmlPropertyMap

from . import __version__, ask, audio, catalog, detect, dictate, export, hardware, keep, meetings, net, notes, paths, share, speech, system, voices
from .engine import Engine
from .library import Library, clock, fluent, parse_transcript, seconds
from .roster import RosterBridge, meeting_room
from .strings import TEXT, table

DEFAULTS = {"ui_language": "", "appearance": "system", "name": "", "auto_notes": True, "speech_model": "", "notes_model": "", "language": "",
            "notes_language": "auto", "template": "general", "custom_style": "", "vocabulary": "", "diarize": True, "live": True, "detect": True,
            "auto_stop": True, "keep_audio": True, "dictation": False, "calendar": "", "hook_url": "", "mic": "", "speaker": "", "setup_seen": False,
            "room": "library", "hue": "", "line": "silk", "reader": "sans", "size": "m", "slim": False, "calm": False, "shelf": True, "custom_templates": "[]", "mcp_changes": False,
            "auto_record": False, "audio_days": "", "background": True, "updates": True, "told_tray": False, "window": "",
            "fluent": True, "shortcuts": True, "private_screen": False, "copies": ""}
ALL, BIN = "*", "::bin"
BIN_DAYS = 30


def local_time(stamp):
    return datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc).astimezone()


class Job:
    def __init__(self, kind, uid, action):
        self.kind, self.uid, self.action = kind, uid, action
        self.stop, self.again = threading.Event(), False          # again: something was hushed, so start over


class Backend(QObject):
    changed = Signal()              # library content
    meetingChanged = Signal()
    # QML reads again before any Python slot of the same signal runs, so it listens to these two, sent once the old answers are gone.
    listsRead = Signal()
    meetingRead = Signal()
    segmentsChanged = Signal()      # only when lines of the open transcript really changed
    recordingChanged = Signal()
    linesChanged = Signal()
    levelChanged = Signal()
    jobChanged = Signal()
    modelsChanged = Signal()
    settingsChanged = Signal()
    textChanged = Signal()
    upcomingChanged = Signal()
    chatChanged = Signal()
    promptChanged = Signal()
    dictationChanged = Signal()
    pairingChanged = Signal()
    devicesChanged = Signal()
    voicesChanged = Signal()
    updateChanged = Signal()
    shown = Signal()                # bring the window forward
    toast = Signal(str, arguments=["message"])
    binnedOne = Signal(str, arguments=["uid"])      # offer to undo
    alarm = Signal(str, arguments=["message"])          # like toast, but it must reach somebody who looks at another window
    ended = Signal(str, arguments=["uid"])          # a recording finished by itself
    ready = Signal(str, str, arguments=["uid", "title"])      # notes are written
    opened = Signal(str, arguments=["uid"])
    seek = Signal(float, arguments=["seconds"])
    _run = Signal(object)

    def __init__(self, root=None, start_background=True):
        super().__init__()
        self._run.connect(lambda action: action(), Qt.ConnectionType.QueuedConnection)
        self.lib = Library(root or paths.library_dir())
        net.use_ledger(self.lib.root / "network.jsonl")
        self.store = QSettings(str(self.lib.root / "settings.ini"), QSettings.Format.IniFormat)
        self.engine = Engine()
        self._text = table(self.language)
        # Hundreds of words on the screen read this. A plain dictionary would be copied whole for every one of them.
        self._words = QQmlPropertyMap.create(self)
        self._words.insert(self._text)
        self._query, self._folder = "", ""
        self._seen = {}                    # answers for QML that hold until something changes
        self._changes = 0
        self.changed.connect(self._forget_seen)
        self._lines, self._lines_of = [], ()
        self.meetingChanged.connect(self._read_lines)
        self._uid = ""
        self._languages = None
        self._update = {"state": "", "version": "", "progress": 0.0}
        self.resident, self.outer = start_background, None
        self._prints = {}
        self._scope = ALL
        self._draft = None                 # question being answered: scope, question, text
        self._upcoming = []
        self._prompt = {}
        self._dictation = ""
        self._pairing = {}
        self.bridge = None
        self.hook_secret = ""
        # recording
        self.rec = self.live = None
        self.rec_uid = ""
        self.rec_lines = []
        self.rec_platform = ""
        self.call_gone = 0.0
        self.seen_call = ""
        self.ticker = QTimer(self)
        self.ticker.setInterval(40)
        self.ticker.timeout.connect(self.levelChanged)
        # work
        self.jobs, self.job = queue.Queue(), None
        self.turn = threading.Lock()          # held while a job hands in its result, and while something is hushed
        self._hushes, self._edits = {}, {}
        self.waiting = []
        self._progress, self._preview = 0.0, ""
        self.downloads = {}
        self.hotkey, self.shortcuts = None, []
        self._to_copy, self._to_drop, self._copies_late = set(), {}, False
        self._told_event = ""
        self.copier = QTimer(self)
        self.copier.setSingleShot(True)
        self.copier.setInterval(1200)
        self.copier.timeout.connect(self._write_copies)
        self._read_due()
        self.closing = False
        self.worker = threading.Thread(target=self._work, daemon=True)
        self.worker.start()
        self.watch = QTimer(self)
        self.watch.setInterval(3000)
        self.watch.timeout.connect(self._watch)
        if start_background:
            self._follow_devices()
            for left in self.lib.root.glob(".backup-*"):          # a backup that was cut off
                shutil.rmtree(left, ignore_errors=True)
            self.recordingChanged.connect(self._stay_awake)
            self.jobChanged.connect(self._stay_awake)
            self._listen_shortcuts()
            self.watch.start()
            QTimer.singleShot(300, self._resume)
            QTimer.singleShot(600, self.refreshCalendar)
            self.daily = QTimer(self)
            self.daily.setInterval(3600 * 1000)
            self.daily.timeout.connect(self._daily)
            self.daily.start()
            QTimer.singleShot(8000, self._daily)
            if self.setting("dictation"):
                self._listen_hotkey(True)

    # Helpers -----------------------------------------------------------------

    def on_main(self, action):
        self._run.emit(action)

    def setting(self, key):
        default = DEFAULTS[key]
        return self.store.value(key, default, type=bool) if isinstance(default, bool) else str(self.store.value(key, default) or "")

    @property
    def language(self):
        chosen = self.setting("ui_language")
        if chosen in ("id", "en"):
            return chosen
        if sys.platform == "win32":
            import ctypes
            return "id" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x21 else "en"
        return "id" if (locale.getlocale()[0] or "").lower().startswith(("id", "indonesian")) else "en"

    def say(self, code, *values):
        """Show a message by key, or an unknown problem by its text."""
        key = code if code in TEXT else f"e_{code}"
        self.toast.emit(self._text[key].format(*values) if key in self._text else self._text["e_unknown"].format(code))

    def warn(self, code):
        self.alarm.emit(self._text[code if code in TEXT else f"e_{code}"])

    def explain(self, exc):
        from urllib.error import URLError
        if isinstance(exc, sqlite3.OperationalError) and "full" in str(exc):
            return "disk"
        if isinstance(exc, ValueError):
            return str(exc) or "unknown"
        if isinstance(exc, OSError) and getattr(exc, "errno", 0) == 28:
            return "disk"
        if isinstance(exc, (URLError, ConnectionError, TimeoutError)):
            return "network"
        if isinstance(exc, PermissionError):
            return "locked"
        return f"{type(exc).__name__}: {exc}"

    def names(self):
        return {"me": self.setting("name") or self._text["me"], "them": self._text["them"], "speaker": self._text["speaker"]}

    def speech_model(self):
        have, chosen = speech.available(), self.setting("speech_model")
        return chosen if chosen in have else (have[-1] if have else "")

    def notes_model(self):
        have = [m.id for m in catalog.of_kind("notes") if catalog.installed(m.id)] if catalog.installed(catalog.ENGINE.id) else []
        chosen = self.setting("notes_model")
        return chosen if chosen in have else (have[-1] if have else "")

    # Text and settings -------------------------------------------------------

    @Property(QObject, constant=True)
    def t(self):
        return self._words

    @Property("QVariantMap", notify=settingsChanged)
    def settings(self):
        return {key: self.setting(key) for key in DEFAULTS} | {"ui": self.language, "hotkey": self.hotkey.name if self.hotkey else dictate.HOTKEYS[0][0], "can_dictate": dictate.supported(), "can_hide": system.can_hide(), "can_link": system.can_link(),
                                                              "can_detect": detect.supported(),
                                                              "resident": self.resident, "can_autostart": system.can_autostart(), "autostart": system.can_autostart() and system.autostart()}

    @Slot(str, "QVariant")
    def set(self, key, value):
        if key not in DEFAULTS:
            return
        self.store.setValue(key, value)
        if key == "ui_language":
            self._text = table(self.language)
            self._words.insert(self._text)
            self.textChanged.emit()
            self.changed.emit()
            self.meetingChanged.emit()
        if key == "dictation":
            self._listen_hotkey(bool(value))
        if key == "calendar":
            self.refreshCalendar()
        if key == "shortcuts":
            self._listen_shortcuts()
        if key == "fluent":
            self.meetingChanged.emit()
        if key == "audio_days":
            self._drop_old_audio()
        self.settingsChanged.emit()
        self.modelsChanged.emit()

    def kept_place(self):
        try:
            return json.loads(self.setting("window") or "{}")
        except ValueError:
            return {}

    @Slot(str, bool)
    def keepPlace(self, place, measured):
        """Where the window was. app.py adds the outer size on Windows."""
        outer = self.outer() if measured and self.outer else self.kept_place().get("outer", [])
        self.set("window", json.dumps(json.loads(place) | {"outer": outer}))

    @Slot(bool)
    def setAutostart(self, on):
        system.autostart(on)
        self.settingsChanged.emit()

    @Slot(str)
    def setHookSecret(self, value):
        self.hook_secret = value

    @Property("QVariantList", notify=textChanged)
    def templates(self):
        return [{"id": key, "name": self._text["tpl_" + key], "own": False, "text": ""} for key in notes.TEMPLATES] + [
            {"id": key, "name": row["name"], "own": True, "text": row["text"]} for key, row in self._own_templates().items()]

    def _own_templates(self):
        try:
            rows = json.loads(self.setting("custom_templates"))
        except ValueError:
            rows = {}
        if not rows and self.setting("custom_style"):          # version 2.0 had a single one
            rows = {"custom": {"name": self._text["tpl_custom"], "text": self.setting("custom_style")}}
        return rows if isinstance(rows, dict) else {}

    @Slot(str, str, str)
    def saveTemplate(self, key, name, text):
        if name.strip() and text.strip():
            key = key or f"own-{int(time.time() * 1000)}"
            self.store.setValue("custom_templates", json.dumps(self._own_templates() | {key: {"name": name.strip(), "text": text.strip()}}))
            self.set("template", key)
            self.textChanged.emit()

    @Slot(str)
    def removeTemplate(self, key):
        rows = self._own_templates()
        rows.pop(key, None)
        self.store.setValue("custom_templates", json.dumps(rows))
        self.store.setValue("custom_style", "")
        self.set("template", "general")
        self.textChanged.emit()

    @Property("QVariantList", notify=textChanged)
    def languages(self):
        """Every language Whisper knows, by its own name, with the likely ones first."""
        if self._languages is None:
            from PySide6.QtCore import QLocale
            odd = {"jw": "Basa Jawa", "su": "Basa Sunda", "haw": "ʻŌlelo Hawaiʻi", "yue": "粵語", "la": "Latina", "tl": "Tagalog", "ht": "Kreyòl ayisyen", "zh": "中文", "en": "English", "es": "Español", "pt": "Português", "sa": "संस्कृतम्"}
            rows = [{"id": c, "name": odd.get(c) or (QLocale(c).nativeLanguageName() or c).capitalize()} for c in speech.CODES]
            first = ["id", "en", "jw", "su", "ms"]
            self._languages = [r for c in first for r in rows if r["id"] == c] + sorted((r for r in rows if r["id"] not in first), key=lambda r: r["name"].casefold())
        return [{"id": "", "name": self._text["auto_detect"]}, {"id": speech.MIXED, "name": self._text["mixed"]}, *self._languages]

    # Library -----------------------------------------------------------------

    def _day(self, moment):
        today = datetime.now().astimezone().date()
        if moment.date() == today:
            return self._text["today"]
        if moment.date() == today - timedelta(days=1):
            return self._text["yesterday"]
        months = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des" if self.language == "id" else "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec"
        label = f"{moment.day} {months.split()[moment.month - 1]}"
        return label if moment.year == today.year else f"{label} {moment.year}"

    def _row(self, meeting):
        moment = local_time(meeting["created"])
        first = next((text for kind, text, _ in export.blocks(meeting.get("notes") or "") if kind == "p"), "")
        busy = self.job and self.job.uid == meeting["id"]
        state = f"s_{self.job.kind}" if busy else "s_waiting" if meeting["id"] in self.waiting else f"s_{meeting['state']}" if meeting["state"] != "ready" else ""
        return {"id": meeting["id"], "title": meeting["title"] or self._text["new_meeting"], "platform": meeting["platform"] or "", "folder": meeting["folder"],
                "day": self._day(moment), "time": moment.strftime("%H:%M" if self.language == "id" else "%I:%M %p").lstrip("0" if self.language == "en" else ""),
                "length": clock(meeting["duration"]) if meeting["duration"] else "", "summary": export.STAMP.sub("", first).strip(), "state": self._text.get(state, "")}

    def _forget_seen(self):
        self._seen.clear()
        self._changes += 1
        self.listsRead.emit()

    @Property(int, notify=listsRead)
    def changes(self):
        return self._changes

    @Property(int, notify=listsRead)
    def openTasks(self):
        return sum(not t["done"] for t in self.tasks)

    def _once(self, name, make):
        """QML asks for the same list from many places. Work it out once per change."""
        if name not in self._seen:
            self._seen[name] = make()
        return self._seen[name]

    @Property("QVariantList", notify=listsRead)
    def meetings(self):
        return self._once("meetings", lambda: [self._row(m) for m in self.lib.list(self._query, self._folder if self._folder not in ("", BIN) else None, binned=self._folder == BIN)])

    @Property("QVariantList", notify=listsRead)
    def recent(self):
        return self._once("recent", lambda: [self._row(m) for m in self.lib.list(limit=6)])

    @Slot(float, result=str)
    def stamp(self, seconds_):
        return clock(seconds_)

    @Slot(str, result="QVariantList")
    def print(self, uid):
        """The voice print of a meeting: 40 pairs of loudness and speaker. Cached until its transcript or sound changes."""
        with self.lib.lock:
            row = self.lib.db.execute("SELECT state, duration, length(transcript) AS spoken FROM meetings WHERE id=?", (uid,)).fetchone()
        if not row or row["state"] == "recording":
            return []
        folder = self.lib.folder(uid)
        cached = folder / "peaks.json"
        key = (row["spoken"], row["duration"], cached.stat().st_mtime if cached.exists() else 0)          # the print shows lengths, not words
        if uid in self._prints and self._prints[uid][0] == key:
            return self._prints[uid][1]
        rows = self.lib.segments(uid)
        try:
            peaks = json.loads(cached.read_text()) if cached.exists() else []
        except ValueError:
            peaks = []
        length = row["duration"] or (rows[-1]["end"] if rows else 0)
        out = []
        if length and rows:
            speakers = list(dict.fromkeys(r["speaker"] for r in rows if r["speaker"]))
            for i in range(40):
                at = (i + 0.5) / 40 * length
                line = next((r for r in rows if r["start"] - length / 80 <= at <= r["end"] + length / 80), None)
                loud = max(peaks[int(i / 40 * len(peaks)):int((i + 1) / 40 * len(peaks))] or [0]) if peaks else (0.35 + (len(line["text"]) * 37 + i * 53) % 60 / 100 if line else 0.04)
                out.append([loud, speakers.index(line["speaker"]) if line and line["speaker"] else -1])
        self._prints[uid] = (key, out)
        return out

    @Slot(str, result="QVariantList")
    def lookup(self, query):
        """Meetings for the command bar."""
        found, words = self.lib.list(query, limit=30 if query.strip() else 6), query.casefold().split()
        # What is typed is usually a title, so those come before meetings that only mention it.
        found.sort(key=lambda m: not all(w in (m["title"] or "").casefold() for w in words))
        return [self._row(m) | {"inside": not all(w in (m["title"] or "").casefold() for w in words)} for m in found[:6]]

    @Slot()
    def refresh(self):
        """Another program may have changed the library while Hush was in the background."""
        stamp = self.lib.db.execute("PRAGMA data_version").fetchone()[0]
        if stamp != getattr(self, "_stamp", stamp):
            self.changed.emit()
            self.meetingChanged.emit()
            self._read_due()
        self._stamp = stamp
        self.upcomingChanged.emit()          # what has begun meanwhile leaves the list

    @Property("QStringList", notify=listsRead)
    def folders(self):
        return self._once("folders", self.lib.folders)

    @Property(int, notify=listsRead)
    def binned(self):
        """How many meetings lie in the bin."""
        return self._once("binned", lambda: len(self.lib.list(binned=True)))

    @Property("QVariantList", notify=listsRead)
    def tasks(self):
        return self._once("tasks", self._tasks)

    def _tasks(self):
        positions, rows = {}, []
        for row in sorted(self.lib.tasks(), key=lambda r: r["id"]):
            index = positions[row["meeting"]] = positions.get(row["meeting"], -1) + 1
            rows.append({"meeting": row["meeting"], "index": index, "text": row["text"], "owner": row["owner"], "due": row["due"], "done": bool(row["done"]),
                         "title": row["title"], "at": row["at"] if row["at"] is not None else -1, "created": row["created"]})
        rows.sort(key=lambda r: r["index"])
        return sorted(rows, key=lambda r: r["created"], reverse=True)

    @Slot(str)
    def find(self, query):
        self._query = query
        self.changed.emit()

    @Slot(str)
    def showFolder(self, name):
        self._folder = name
        self.changed.emit()

    @Slot(str, str)
    def move(self, uid, folder):
        self.lib.update(uid, folder="" if folder.strip() == BIN else folder.strip())
        self._copy_soon(uid)
        self.changed.emit()
        self.meetingChanged.emit()

    def _idle(self, uid):
        return uid != self.rec_uid and uid not in self.waiting and not (self.job and self.job.uid == uid)

    @Slot(str)
    def remove(self, uid):
        """Into the bin, from where it can come back for thirty days."""
        row = self.lib.get(uid)
        if not row or not self._idle(uid):
            return
        self._take_back(row)
        self._settle(uid)          # a meeting from a backup may still be marked as unfinished work
        self.lib.update(uid, binned=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), copy="")
        self._left(uid)
        self.binnedOne.emit(uid)

    @Slot(str)
    def restore(self, uid):
        if self.lib.get(uid):
            self.lib.update(uid, binned="")
            self._copy_soon(uid)
            self.changed.emit()
            self.meetingChanged.emit()

    @Slot(str)
    def erase(self, uid):
        """Gone for good: sound, words, notes, and what safety copies hold."""
        row = self.lib.get(uid)
        if row and self._idle(uid):
            self._take_back(row)
            self._start_over(uid)
            self.lib.delete(uid)
            self._left(uid)
            self.chatChanged.emit()

    @Slot()
    def emptyBin(self):
        for row in self.lib.list(binned=True):
            if self._idle(row["id"]):
                self._start_over(row["id"])
                self.lib.delete(row["id"])
        self.chatChanged.emit()
        self._left(self._uid if not self.lib.get(self._uid) else "")

    def _sweep(self):
        """A player lets go of its file a moment after it was told to. Finish what had to wait for that."""
        if not self.closing:
            self.lib.sweep()
            for mark in self.lib.root.glob(f"*/{audio.GONE}"):
                audio.drop(mark.parent)

    def _left(self, uid):
        QTimer.singleShot(2000, self._sweep)
        if uid and uid == self._uid:
            self._uid = ""
        self.changed.emit()
        self.meetingChanged.emit()

    @property
    def _shelf(self):
        """The folder a new meeting belongs to."""
        return "" if self._folder == BIN else self._folder

    @Slot(result=str)
    def blank(self):
        uid = self.lib.new(self._text["new_meeting"], folder=self._shelf)
        self.changed.emit()
        self.open(uid)
        return uid

    # The open meeting ----------------------------------------------------------

    @Slot(str)
    def open(self, uid):
        if not self.lib.get(uid):
            return
        self._uid = uid
        self.meetingChanged.emit()
        self.chatChanged.emit()
        self.opened.emit(uid)

    @Slot(str, result=bool)
    def exists(self, uid):
        row = self.lib.get(uid)
        return bool(row and not row["binned"])

    @Slot(str)
    def follow(self, uid):
        """A hush:// link was opened."""
        self.open(uid) if self.lib.get(uid) else self.say("link_gone")

    @Slot(str, result=str)
    def titleOf(self, uid):
        row = self.lib.get(uid)
        return self._row(row)["title"] if row else ""

    @Slot(str, float)
    def openAt(self, uid, at):
        if uid != self._uid:
            self.open(uid)
        if at >= 0:
            self.seek.emit(at)

    @Property("QVariantMap", notify=meetingRead)
    def meeting(self):
        return self._once("meeting", self._meeting)

    def _shown(self, rows):
        """Transcript lines as the user reads them."""
        if not self.setting("fluent") or not notes.guess_language(" ".join(r["text"] for r in rows[:400]), ""):
            return rows
        return [r | {"text": fluent(r["text"])} for r in rows]

    def _read_lines(self):
        """The transcript is by far the largest part, so the window gets it again only when it changed."""
        self._seen.pop("meeting", None)
        rows = self.lib.segments(self._uid) if self._uid else []
        key = (self._uid, self.setting("fluent"), [(r["id"], r["speaker"], r["text"]) for r in rows])
        if key != self._lines_of:
            self._lines_of = key
            self._set_lines(rows)
        self.meetingRead.emit()

    def _set_lines(self, rows):
        speakers = {name: i for i, name in enumerate(dict.fromkeys(r["speaker"] for r in rows if r["speaker"]))}
        self._lines = [{"id": r["id"], "start": r["start"], "end": r["end"], "clock": clock(r["start"]), "speaker": r["speaker"], "text": s["text"], "raw": r["text"],
                        "voice": speakers.get(r["speaker"], -1)} for r, s in zip(rows, self._shown(rows))]
        self.segmentsChanged.emit()

    @Property("QVariantList", notify=segmentsChanged)
    def segments(self):
        return self._lines

    def _meeting(self):
        row = self.lib.get(self._uid) if self._uid else None
        if not row:
            return {}
        folder = self.lib.folder(self._uid)
        files = audio.tracks(folder)
        return self._row(row) | {
            "binned": bool(row["binned"]), "created": local_time(row["created"]).strftime("%Y-%m-%d %H:%M"),
            "notes": row["notes"], "jottings": row["jottings"], "jot_html": export.inline(row["jottings"], "at:", "MUTED").replace("\n", "<br>"),
            "marks": [seconds(s) for s in export.STAMP.findall(row["jottings"])], "stale": bool(row["stale"]), "duration": row["duration"], "raw_title": row["title"],
            "blocks": [{"kind": k, "text": export.inline(t, "at:", "MUTED"), "done": d} for k, t, d in export.blocks(row["notes"])],
            "speakers": list(dict.fromkeys(r["speaker"] for r in self._lines if r["speaker"])), "people": self.lib.people(self._uid), "quiet": self.lib.quiet(self._uid),
            "can_undo": bool(row["notes_before"].strip()),
            "audio": [QUrl.fromLocalFile(str(p)).toString() for p in files], "has_audio": bool(files),
            "peaks": self._peaks(self._uid, files), "busy": not self._idle(self._uid), "recording": self._uid == self.rec_uid}

    def _peaks(self, uid, files):
        if not files or uid == self.rec_uid:
            return []
        cached = self.lib.folder(uid) / "peaks.json"
        if cached.exists():
            try:
                return json.loads(cached.read_text())
            except ValueError:
                pass
        values = audio.peaks(self.lib.folder(uid))
        if values:
            try:
                cached.write_text(json.dumps(values))
            except OSError:          # a full disk must not empty the page
                pass
        return values

    @Slot(str, str)
    def setTitle(self, uid, title):
        row = self.lib.get(uid)
        if row and title.strip() and title.strip() != row["title"]:
            self.lib.update(uid, title=title.strip(), auto_title=0)
            self._copy_soon(uid)
            self.changed.emit()
            self.meetingChanged.emit()

    @Slot(str, str)
    def setDate(self, uid, text):
        """An imported recording may be from another day."""
        try:
            moment = datetime.strptime(text.strip(), "%Y-%m-%d %H:%M").astimezone(timezone.utc)
        except (ValueError, OSError, OverflowError):
            return self.say("bad_date")
        if self.lib.get(uid):
            self.lib.update(uid, created=moment.strftime("%Y-%m-%d %H:%M:%S"))
            self._copy_soon(uid)
            self.changed.emit()
            self.meetingChanged.emit()

    @Slot(str, str)
    def setJottings(self, uid, text):
        """The user's own notes. During a recording this runs with every pause in typing, so it stays quiet."""
        row = self.lib.get(uid)
        if not row or row["jottings"] == text:
            return
        self.lib.update(uid, jottings=text)
        if uid != self.rec_uid:
            self._edited(uid)
            self.lib.update(uid, stale=int(bool(row["notes"])))
            self._copy_soon(uid)
            self.meetingChanged.emit()

    def _edited(self, uid):
        """Notes that are being written right now do not know this yet."""
        self._edits[uid] = self._edits.get(uid, 0) + 1

    def _save_notes(self, uid, markdown, stale=False, rewritten=False):
        row = self.lib.get(uid)
        if not row:
            return
        old = row["notes"] or ""
        if rewritten and old.strip():
            markdown = notes.keep_ticks(old, markdown)
            self.lib.update(uid, notes_before=old)
        self.lib.update(uid, notes=markdown, stale=int(stale))
        self.lib.set_tasks(uid, notes.tasks_from(markdown))
        self._copy_soon(uid)
        self.changed.emit()
        if uid == self._uid:
            self.meetingChanged.emit()

    @Slot(str, str)
    def setNotes(self, uid, markdown):
        row = self.lib.get(uid)
        if row and markdown != row["notes"]:
            self._save_notes(uid, markdown, bool(row["stale"]))

    @Slot(str)
    def undoNotes(self, uid):
        """Swap the notes with the version before they were written again."""
        row = self.lib.get(uid)
        if row and row["notes_before"].strip():
            self.lib.update(uid, notes_before=row["notes"])
            self._save_notes(uid, row["notes_before"], bool(row["stale"]))

    @Slot(str, int, bool)
    def checkTask(self, uid, index, done):
        row = self.lib.get(uid)
        if row:
            self._save_notes(uid, notes.check_task(row["notes"], index, done), bool(row["stale"]))

    @Slot(int, str)
    def editSegment(self, segment, text):
        if not self.lib.get(self._uid):
            return
        self.lib.edit_segment(self._uid, segment, text)
        self._edited(self._uid)
        if self.lib.get(self._uid)["notes"]:
            self.lib.update(self._uid, stale=1)
        self._copy_soon(self._uid)
        self.meetingChanged.emit()

    @Slot(int, str)
    def setSpeaker(self, segment, name):
        """One line was given to the wrong person."""
        if name.strip():
            self.lib.set_speaker(self._uid, segment, name.strip())
            self._edited(self._uid)
            self._copy_soon(self._uid)
            self.meetingChanged.emit()

    @Slot(str, str, bool)
    def replaceWord(self, old, new, learn):
        """Correct a misheard name or term in the whole meeting and, if wanted, listen for it from now on."""
        old, new, uid = old.strip(), new.strip(), self._uid
        if not old or not new or not uid:
            return
        count = self.lib.replace(uid, old, new)
        if count:
            self._edited(uid)
            self.lib.set_tasks(uid, notes.tasks_from(self.lib.get(uid)["notes"]))
        words = [w.strip() for w in self.setting("vocabulary").split(",") if w.strip()]
        if learn and new.casefold() not in map(str.casefold, words):
            self.set("vocabulary", ", ".join([*words, new]))
        self._copy_soon(uid)
        self.changed.emit()
        self.meetingChanged.emit()
        self.say("replaced", count) if count else self.say("replaced_none", old)

    # Voices the user chose to remember

    @Property("QStringList", notify=voicesChanged)
    def voices(self):
        return list(self.lib.known_voices())

    @Slot(str)
    def forgetVoice(self, name):
        self.lib.forget_voice(name)
        self.voicesChanged.emit()

    @Slot(str)
    def rememberVoice(self, name):
        uid = self._uid

        def learn(job):
            rows = [r for r in self.lib.segments(uid) if r["speaker"] == name]
            files = audio.tracks(self.lib.folder(uid))
            # On a call the others are on the call track. The microphone holds only the user.
            path = next((p for p in files if audio.track_kind(p) == audio.CALL and name != self.names()["me"]), files[0] if files else None)
            found = voices.voice_print(audio.sound(path), [(r["start"], r["end"]) for r in rows]) if path else None
            if not found:
                raise ValueError("voice_short")
            self.lib.know_voice(name, found)
            self.on_main(lambda: (self.voicesChanged.emit(), self.say("voice_known", name)))
        if not voices.available():
            return self.say("voice_short")
        self._queue("listening", ALL, learn)

    @Slot(str, str)
    def renameSpeaker(self, old, new):
        if new.strip() and old != new.strip():
            self.lib.rename_speaker(self._uid, old, new.strip())
            self._edited(self._uid)
            self._copy_soon(self._uid)
            self.meetingChanged.emit()

    @Slot(float, float)
    def hushPart(self, start, end):
        """Erase part of a finished meeting: sound, text and tasks."""
        uid = self._uid
        if not self.lib.get(uid):
            return
        length = audio.duration(self.lib.folder(uid))
        if length > start:
            end = min(end, length)          # never into sound that is still to come
        try:
            for path in audio.tracks(self.lib.folder(uid)):
                audio.silence_file(path, start, end)
        except (ValueError, OSError):
            return self.say("not_wav")
        self._start_over(uid)
        self.lib.hush(uid, start, end)
        self.lib.set_tasks(uid, notes.tasks_from(self.lib.get(uid)["notes"]))
        (self.lib.folder(uid) / "peaks.json").unlink(missing_ok=True)
        self._to_copy.add(uid)
        self._write_copies()          # at once: the copy outside the library must forget it too
        self.changed.emit()
        self.meetingChanged.emit()
        self.chatChanged.emit()
        self.say("hushed")

    def _start_over(self, uid):
        """What a job is making right now may hold words that were just hushed. Its work is thrown away and done again."""
        with self.turn:
            self._hushes[uid] = self._hushes.get(uid, 0) + 1
            job = self.job
            if job and (job.uid == uid or job.kind == "answering"):
                job.again, self._preview = True, ""
                job.stop.set()
                self.engine.interrupt()

    # Copies outside the library: a folder of Markdown files, and one backup file

    def _copy_soon(self, uid):
        self._to_copy.add(uid)
        self.copier.start(1200)

    def _take_back(self, row):
        """Remove the Markdown copy of a meeting, later when its file or drive cannot be reached now."""
        if row["copy"]:
            try:
                keep.drop_copy(row["copy"], row["id"])
            except OSError:
                self._to_drop[row["copy"]] = row["id"]
                self._keep_due()

    def _due(self):
        return self.lib.root / "copies.due"

    def _read_due(self):
        """Copies that could not be written last time, or that belong to a meeting another program changed."""
        try:
            rows = [line.split("\t") for line in self._due().read_text(encoding="utf-8").splitlines() if line]
            self._due().unlink()
        except (OSError, UnicodeDecodeError):
            return
        self._to_drop |= {row[1]: row[0] for row in rows if len(row) == 2}
        self._to_copy |= {row[0] for row in rows if len(row) == 1}
        self.copier.start(1200)

    def _keep_due(self):
        """Try again in a minute, and after the next start as well."""
        if not self._to_copy and not self._to_drop:
            self._copies_late = False
            return self._due().unlink(missing_ok=True)
        try:
            self._due().write_text("\n".join([*self._to_copy, *(f"{uid}\t{path}" for path, uid in self._to_drop.items())]), encoding="utf-8")
        except OSError:          # a full disk; the list is still in memory
            pass
        self.copier.start(60000)
        if not self._copies_late:
            self._copies_late = True
            self.say("copies")

    def _write_copies(self):
        """Markdown files follow the library. A file written earlier is kept in step even after the folder was switched off."""
        waiting, self._to_copy = self._to_copy, set()
        drops, self._to_drop = self._to_drop, {}
        folder = self.setting("copies")
        for path, uid in drops.items():
            try:
                keep.drop_copy(path, uid)
            except OSError:
                self._to_drop[path] = uid
        for uid in waiting:
            row = self.lib.get(uid)
            if not row or row["binned"] or not (folder or row["copy"]):
                continue
            rows = self.lib.segments(uid)
            if not rows and not row["notes"] and not row["jottings"]:          # nothing to write, or nothing left after hushing
                self._take_back(row)
                self.lib.update(uid, copy="")
                continue
            people = list(dict.fromkeys([*(r["speaker"] for r in rows if r["speaker"]), *self.lib.people(uid)]))
            try:
                if not folder and not Path(row["copy"]).exists() and not keep.away(row["copy"]):          # the user deleted it
                    self.lib.update(uid, copy="")
                    continue
                path = keep.write_copy(folder or Path(row["copy"]).parent, row, self._shown(rows), people, self._text)
                if row["copy"] and Path(row["copy"]) != Path(path):
                    self._take_back(row)
                self.lib.update(uid, copy=path)
            except OSError:
                self._to_copy.add(uid)
        self._keep_due()

    @Slot(QUrl)
    def copyTo(self, folder):
        """Keep a Markdown file of every meeting in this folder from now on. An empty address stops it."""
        path = Path(folder.toLocalFile()) if folder.toLocalFile() else None
        if path and (path == self.lib.root or self.lib.root in path.parents):
            return self.say("copies")
        self.set("copies", str(path) if path else "")
        if path:
            self._to_copy |= {m["id"] for m in self.lib.list()}
            self._write_copies()

    @Slot(QUrl)
    def backup(self, target):
        path = Path(target.toLocalFile())
        path = path if path.suffix.lower() == ".zip" else path.with_name(path.name + ".zip")

        def go(job):
            try:
                keep.backup(self.lib.path, path, self._report, job.stop.is_set)
            except InterruptedError:
                raise catalog.Cancelled from None
            self.on_main(lambda: self.say("backup_done"))
        self._queue("saving", ALL, go)

    @Slot(QUrl)
    def bringBack(self, source):
        path = Path(source.toLocalFile())

        def go(job):
            try:
                count = keep.restore(self.lib, path, self._report)
            finally:          # a damaged file may still have brought some meetings
                self.on_main(lambda: (self._resume(), self.voicesChanged.emit()))
            self.on_main(lambda: self.say("restore_done", count))
        self._queue("restoring", ALL, go)

    # Copy to the clipboard, with formatting for Word and mail and plain Markdown for everything else

    def _to_clipboard(self, markdown_, html_):
        from PySide6.QtCore import QStringListModel
        # Qt lets go of the clipboard after Python has ended, which crashes on an object made here. So Qt makes it.
        model = QStringListModel(["-"])
        data = model.mimeData([model.index(0)])
        for kind in data.formats():
            data.removeFormat(kind)
        data.setText(markdown_)
        data.setHtml(html_)
        QGuiApplication.clipboard().setMimeData(data)
        self.say("copied")

    @Slot(bool)
    def copyMeeting(self, transcript):
        """Notes, or the transcript, with the title, day and people on top."""
        row, rows = self.lib.get(self._uid), self.lib.segments(self._uid)
        if not row:
            return
        people = ", ".join(dict.fromkeys(r["speaker"] for r in rows if r["speaker"]))
        about = "  ".join(filter(None, (local_time(row["created"]).strftime("%d/%m/%Y %H:%M"), people)))
        part = row | {"notes": "" if transcript else row["notes"], "jottings": "" if transcript else row["jottings"]}
        self._to_clipboard(export.markdown(part, self._shown(rows) if transcript else [], self._text).replace("\n", f"\n\n{about}\n", 1),
                           export.snippet(part, self._shown(rows) if transcript else [], self._text, about))

    @Slot()
    def copyLink(self):
        self.copy(f"hush://meeting/{self._uid}")

    @Slot(str)
    def copy(self, text):
        QGuiApplication.clipboard().setText(text)
        self.say("copied")

    @Slot(QUrl)
    def exportTo(self, target):
        path, uid = Path(target.toLocalFile()), self._uid
        meeting, segments = self.lib.get(uid), self._shown(self.lib.segments(uid))
        if not meeting:
            return
        try:
            kind = path.suffix.lower()
            if kind not in (".docx", ".pdf", ".html", ".srt", ".md"):
                path, kind = path.with_name(path.name + ".md"), ".md"
            path.open("ab").close()          # another app may hold it, and the PDF writer would not say so
            if kind == ".docx":
                export.docx(path, meeting, segments, self._text)
            elif kind == ".pdf":
                export.pdf(path, meeting, segments, self._text)
            elif kind == ".html":
                export.page(path, meeting, segments, self._text)
            elif kind == ".srt":
                path.write_text(export.srt(segments), encoding="utf-8")
            else:
                path.write_text(export.markdown(meeting, segments, self._text), encoding="utf-8")
            self.say("exported")
        except Exception as exc:
            self.say(self.explain(exc))

    @Slot(str)
    def showFiles(self, uid):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.lib.folder(uid) if uid else self.lib.root)))

    @Slot(QUrl)
    def importFile(self, source):
        path = Path(source.toLocalFile())
        if not path.is_file():
            return
        suffix = path.suffix.lower()
        if suffix in (".txt", ".md", ".srt", ".vtt"):
            try:
                text = export.read_text(path)
            except OSError as exc:
                return self.say(self.explain(exc))
            rows = export.read_subtitles(text) if suffix in (".srt", ".vtt") else parse_transcript(text)
            if not rows:
                return self.say("empty_transcript")
            uid = self.lib.new(path.stem, folder=self._shelf)
            self.lib.set_segments(uid, rows)
            self.lib.update(uid, duration=rows[-1]["end"] if rows[-1]["start"] else 0)
            self.changed.emit()
            self.open(uid)
            self._copy_soon(uid)
            if self.setting("auto_notes") and self.notes_model():
                self.writeNotes(uid)
            return
        uid = self.lib.new(path.stem, folder=self._shelf, state="waiting")
        (self.lib.folder(uid) / ".source").write_text(str(path), encoding="utf-8")          # to start again after Hush was closed
        self.changed.emit()
        self.open(uid)
        self._bring(uid, path)

    def _bring(self, uid, path):
        def bring(job):
            source = self.lib.folder(uid) / ".source"
            try:
                length = audio.import_audio(path, self.lib.folder(uid) / "import.wav", job.stop.is_set)
            except Exception as exc:
                if self.closing:
                    raise catalog.Cancelled from None
                self._drop_import(uid)
                if isinstance(exc, InterruptedError):
                    raise catalog.Cancelled from None
                raise exc if isinstance(exc, (ValueError, OSError)) else ValueError("no_audio")
            self.lib.update(uid, duration=length)
            source.unlink(missing_ok=True)
            job.action = lambda job: self._transcribe(job, uid)          # done with the file, should this start over
            self._transcribe(job, uid)
        self._queue("transcribing", uid, bring)

    def _drop_import(self, uid):
        self.lib.delete(uid)
        self.on_main(lambda: self._left(uid))

    # Jobs ----------------------------------------------------------------------

    def _queue(self, kind, uid, action):
        job = Job(kind, uid, action)
        if uid not in (ALL, ""):
            self.waiting.append(uid)
        self.jobs.put(job)
        self._job_moved()
        return job

    def _job_moved(self):
        self.on_main(lambda: (self.jobChanged.emit(), self.changed.emit(), self.meetingChanged.emit()))

    def _work(self):
        """One job at a time, so models never compete for memory."""
        while True:
            try:
                job = self.jobs.get(timeout=20)
            except queue.Empty:
                self.engine.rest()
                if not self.rec and not self._dictation:
                    speech.rest()
                continue
            if job is None:
                return
            with self.turn:
                self.job, self._progress, self._preview = job, 0.0, ""
                if job.uid in self.waiting:
                    self.waiting.remove(job.uid)
            self._job_moved()
            busy = True
            while busy:
                code, whole = "", False
                try:
                    if job.stop.is_set():
                        raise catalog.Cancelled
                    job.action(job)
                    whole = True
                except catalog.Cancelled:
                    pass
                except Exception as exc:
                    code = self.explain(exc)
                try:
                    if whole or not self.closing:          # what closing Hush cut off goes on after the next start
                        self._settle(job.uid)
                except sqlite3.Error:          # the library closed while this was ending
                    return
                with self.turn:
                    busy = job.again and not self.closing
                    if busy:
                        job.again = False
                        job.stop.clear()
                        self._progress, self._preview = 0.0, ""
                    else:
                        self.job = None
            if code:
                self.on_main(lambda code=code: self.say(code))
            self._job_moved()
            self.on_main(self.chatChanged.emit)

    def _settle(self, uid):
        row = self.lib.get(uid) if uid not in (ALL, "") else None
        if row and row["state"] not in ("ready", "failed"):
            self.lib.update(uid, state="ready" if row["state"] == "writing" or self.lib.segments(uid) else "failed")

    def _hand_in(self, job, action):
        """Save what a job made, unless something was hushed meanwhile."""
        with self.turn:
            if job.again or job.uid not in ("", ALL) and not self.lib.get(job.uid):
                raise catalog.Cancelled
            action()

    def _report(self, fraction):
        self._progress = float(fraction)
        self.on_main(self.jobChanged.emit)

    @Property("QVariantMap", notify=jobChanged)
    def work(self):
        job = self.job
        if not job:
            return {"kind": "", "uid": "", "progress": 0.0, "preview": "", "label": ""}
        return {"kind": job.kind, "uid": job.uid, "progress": self._progress, "preview": self._preview, "label": self._text.get("s_" + job.kind, "")}

    @Slot()
    def stopWork(self):
        if self.job:
            self.job.stop.set()
            self.engine.interrupt()

    @Slot(str)
    def leaveQueue(self, uid):
        """A meeting that waits for its turn need not have one."""
        with self.turn:          # a job that is being taken this very moment is no longer in the queue
            job = next((j for j in list(self.jobs.queue) if j and j.uid == uid), None)
            if not job:
                return
            job.stop.set()
            job.uid = ""          # the meeting may wait for something else by the time this comes up
            self.waiting.remove(uid)
        if (self.lib.folder(uid) / ".source").exists():
            self._drop_import(uid)
        else:
            self._settle(uid)
        self._job_moved()

    @Slot(str)
    def transcribe(self, uid):
        if not self.speech_model():
            return self.say("speech_model_missing")
        if not self._idle(uid):
            return
        self._queue("transcribing", uid, lambda job: self._transcribe(job, uid))

    @Slot(str, str, str, int)
    def transcribeWith(self, uid, model, language, people):
        """Transcribe again with another model, language or number of speakers, without changing the settings."""
        if self._idle(uid):
            self._queue("transcribing", uid, lambda job: self._transcribe(job, uid, model, language, people))

    def _transcribe(self, job, uid, model="", language=None, people=0):
        self.lib.update(uid, state="transcribing")
        since, old = self.lib.get(uid)["since"] if not model and language is None else 0.0, self.lib.segments(uid)
        # The earlier sound may be deleted already while the recording went on. Its words exist only here, so they stay.
        silent = audio.begins(self.lib.folder(uid)) if old else 0.0
        if any(r["end"] <= silent + 0.5 for r in old):
            since = max(since, silent)
        before = [r for r in old if r["start"] < since]
        rows = speech.transcribe_meeting(self.lib.folder(uid), model or self.speech_model(), self.names(), self.setting("language") if language is None else language, self.setting("vocabulary"),
                                         self.setting("diarize"), people, self.lib.known_voices(), self._report, job.stop.is_set, since, before)
        hushed = self.lib.quiet(uid)
        rows = [r for r in rows if not any(q["start"] <= (r["start"] + r["end"]) / 2 < q["end"] for q in hushed)]
        writes = bool(rows and self.setting("auto_notes") and self.notes_model())

        def save():
            self.lib.set_segments(uid, before + rows)
            self.lib.update(uid, state="writing" if writes else "ready", since=0, stale=int(bool(before and rows and self.lib.get(uid)["notes"])) or self.lib.get(uid)["stale"])
        self._hand_in(job, save)
        self.on_main(lambda: self._copy_soon(uid))
        if not self.setting("keep_audio") and rows and not audio.drop(self.lib.folder(uid)):
            self.on_main(lambda: (self.meetingChanged.emit(), QTimer.singleShot(2000, self._sweep)))
        if not rows and before:          # recorded on, but nobody spoke: what was there stays as it is
            return
        if not rows:
            raise ValueError("no_speech")
        if writes:
            job.kind, job.action = "writing", lambda job: self._write(job, uid)
            self._progress = 0.0
            self._job_moved()
            self._write(job, uid)

    @Slot(str)
    def writeNotes(self, uid):
        if not self.notes_model():
            return self.say("notes_model_missing")
        if self._idle(uid) and self.lib.get(uid):
            self.lib.update(uid, state="writing")          # so it goes on when Hush is closed before the notes are done
            self._queue("writing", uid, lambda job: self._write(job, uid))

    def _write(self, job, uid):
        speech.unload()
        self.lib.update(uid, state="writing")
        meeting, last = self.lib.get(uid), [0.0]
        hushes, edits = self._hushes.get(uid, 0), self._edits.get(uid, 0)

        def show(text):
            if time.monotonic() - last[0] > 0.12:
                last[0], self._preview = time.monotonic(), text
                self.on_main(self.jobChanged.emit)
        template, own = self.setting("template"), self._own_templates()
        data, markdown, _ = notes.write(self.engine, self.notes_model(), self.lib.segments(uid), self.setting("notes_language"),
                                        own[template]["text"] if template in own else template if template in notes.TEMPLATES else "general", "", meeting["jottings"], show, self._report, job.stop.is_set)

        def save():          # on the main thread, like hushing and editing
            row = self.lib.get(uid)
            if not row:
                return
            if hushes != self._hushes.get(uid, 0):
                return self.writeNotes(uid)          # does nothing while the job is still there: then it starts over by itself
            if row["title"] in ("", *TEXT["new_meeting"]) and data["title"]:
                self.lib.update(uid, title=data["title"], auto_title=1)
            self._save_notes(uid, markdown, edits != self._edits.get(uid, 0), rewritten=True)
            self.ready.emit(uid, self.titleOf(uid))
        self._hand_in(job, lambda: self.on_main(save))
        if self.setting("hook_url") and self.hook_secret:
            try:
                share.notify(self.setting("hook_url"), self.hook_secret, uid)
            except Exception:
                self.on_main(lambda: self.say("webhook"))

    # Ask -------------------------------------------------------------------------

    @Slot(str)
    def setScope(self, scope):
        """'' asks the open meeting, '*' the library, 'folder:Name' one folder."""
        self._scope = scope
        self.chatChanged.emit()

    def _scope_key(self):
        return self._scope or self._uid

    @Property("QVariantList", notify=chatChanged)
    def chat(self):
        scope = self._scope_key()
        rows = [{"question": r["question"], "answer": self._cite(r["answer"]), "sources": json.loads(r["sources"]), "live": False} for r in self.lib.questions(scope)] if scope else []
        if self._draft and self._draft["scope"] == scope:
            rows.append({"question": self._draft["question"], "answer": self._cite(self._draft["text"]), "sources": [], "live": True})
        return rows

    @staticmethod
    def _cite(text):
        html = export.inline(text).replace("\n", "<br>")
        return ask.SOURCE.sub(r'<a href="source:\1" style="color:MUTED;text-decoration:none"><b>&nbsp;[\1]</b></a>', html)

    @Slot(str)
    def ask(self, question):
        question, scope = question.strip(), self._scope_key()
        if not question or not scope or self._draft:
            return
        if not self.notes_model():
            return self.say("notes_model_missing")
        self._draft = {"scope": scope, "question": question, "text": ""}
        self.chatChanged.emit()

        def go(job):
            self._draft = {"scope": scope, "question": question, "text": ""}
            try:
                speech.unload()
                last = [0.0]

                def show(text):
                    if time.monotonic() - last[0] > 0.08:
                        last[0], self._draft["text"] = time.monotonic(), ask.SOURCE.sub("", text)
                        self.on_main(self.chatChanged.emit)
                folder = scope[7:] if scope.startswith("folder:") else None
                uid = None if scope == ALL or folder else scope
                text, sources = ask.answer(self.engine, self.notes_model(), self.lib, question, uid, folder, self.lib.questions(scope), show, job.stop.is_set)
                self._hand_in(job, lambda: self.lib.remember(scope, question, text, json.dumps(sources)))
            finally:
                self._draft = None
        self._queue("answering", ALL, go)

    @Slot()
    def clearChat(self):
        if not self._draft:
            self.lib.forget_questions(self._scope_key())
            self.chatChanged.emit()

    # Recording ---------------------------------------------------------------------

    @Property("QVariantMap", notify=recordingChanged)
    def recording(self):
        on = self.rec is not None
        row = self.lib.get(self.rec_uid) if on else None
        return {"on": on, "uid": self.rec_uid, "paused": bool(on and self.rec.paused), "off": bool(on and self.rec.off_record), "live": self.live is not None,
                "title": row["title"] if row else "", "jottings": row["jottings"] if row else ""}

    @Property("QVariantList", notify=linesChanged)
    def lines(self):
        return self.rec_lines

    @Property(float, notify=levelChanged)
    def level(self):
        if not self.rec or self.rec.paused or self.rec.off_record:
            return 0.0
        return min(1.0, (self.rec.level() * 7) ** 0.6)

    @Property(str, notify=levelChanged)
    def elapsed(self):
        return clock(self.rec.clock()) if self.rec else "00:00"

    @Slot(result="QVariantMap")
    def devices(self):
        try:
            mics = audio.microphones()
            chosen = next((m for m in mics if m["name"] == self.setting("mic")), None) or audio.default_microphone(mics)
        except Exception:
            mics, chosen = [], None
        try:
            outs = audio.speakers()
        except Exception:
            outs = []
        out = next((s for s in outs if s["name"] == self.setting("speaker")), None) or (outs[0] if outs else None)
        return {"mics": [m["name"] for m in mics], "speakers": [s["name"] for s in outs],
                "mic": "" if self.setting("mic") == "-" else chosen["name"] if chosen else "", "speaker": "" if self.setting("speaker") == "-" else out["name"] if out else ""}

    def _chosen(self):
        """(microphone, speaker) to record from, as the audio library numbers them now."""
        pick = self.devices()
        return (next((m["index"] for m in audio.microphones() if m["name"] == pick["mic"]), None) if pick["mic"] else None,
                next((s["index"] for s in audio.speakers() if s["name"] == pick["speaker"]), None) if pick["speaker"] else None)

    def _follow_devices(self):
        """Headsets come and go, also in the middle of a call. Qt says when, and the recording moves along."""
        from PySide6.QtMultimedia import QMediaDevices
        self.hardware, self.moved = QMediaDevices(self), QTimer(self)
        self.moved.setSingleShot(True)
        self.moved.setInterval(900)          # one headset announces itself several times
        self.moved.timeout.connect(self._devices_moved)
        self.hardware.audioInputsChanged.connect(self.moved.start)
        self.hardware.audioOutputsChanged.connect(self.moved.start)

        def now():
            return bytes(QMediaDevices.defaultAudioInput().id()), bytes(QMediaDevices.defaultAudioOutput().id()), {bytes(d.id()) for d in (*QMediaDevices.audioInputs(), *QMediaDevices.audioOutputs())}
        self._hardware_now, self._hardware_was = now, now()

    def _devices_moved(self):
        if self._dictation:
            return self.moved.start()          # wait until the sentence is typed
        was, self._hardware_was = self._hardware_was, self._hardware_now()
        if not self.rec:
            audio.rescan()
        elif was[:2] != self._hardware_was[:2] or was[2] - self._hardware_was[2]:
            self.say("device_moved") if self.rec.switch(self._chosen) else self.warn("device_lost")
        self.devicesChanged.emit()

    @Slot(str)
    def goOn(self, uid):
        """The meeting was not over after all: record on at its end."""
        row = self.lib.get(uid)
        if row and not row["binned"] and self._idle(uid) and not self.rec:
            if not (self.lib.folder(uid) / audio.GONE).exists() or audio.drop(self.lib.folder(uid)):
                # A transcript that came without times still needs a place before the new sound, and so does a part that was hushed.
                last = max((r["end"] for r in self.lib.segments(uid) + self.lib.quiet(uid)), default=0.0)
                self._start(uid, max(row["duration"], last, audio.duration(self.lib.folder(uid))), "")          # the old call is over, so its end must not finish this
            else:
                self.say("locked")

    @Slot(str, str)
    def record(self, title="", platform=""):
        if self.rec:
            return
        self._start("", 0.0, platform, title)

    def _start(self, uid, first, platform, title=""):
        try:
            mic, out = self._chosen()
        except Exception:
            return self.say("device")
        if mic is None and out is None:
            return self.say("no_source")
        if shutil.disk_usage(self.lib.root).free < 200e6:          # not even an hour and a half of sound
            return self.say("disk")
        self.rec_platform = platform or detect.current_call()
        again = bool(uid)
        event = self._planned(1800, 900) if not again and not title else None
        if event and event["platform"] and self.rec_platform and event["platform"] != self.rec_platform:
            event = None
        uid = uid or self.lib.new(title or event and event["title"] or self._text["new_meeting"], self.rec_platform, "recording", self._shelf)
        if event:
            self.lib.add_people(uid, event.get("people", []))
        # What was said earlier has its transcript, unless that never worked.
        since = first if again and self.lib.segments(uid) else 0.0
        model = speech.live_model(self.speech_model()) if self.setting("live") else None
        live = speech.Live(model, lambda kind, row: self.on_main(lambda: self._heard(uid, kind, row)), lambda code: self.on_main(lambda: self.say(code)),
                           self.setting("language"), self.setting("vocabulary")) if model else None
        recorder = audio.Recorder(self.lib.folder(uid), live.feed if live else None, first, lambda: self.on_main(self._woke), lambda: self.on_main(lambda: self.warn("disk_recording")))
        try:
            recorder.start(mic, out)
        except Exception:
            if not again:
                self.lib.delete(uid)
            return self.say("device")
        if again:
            self.lib.update(uid, state="recording", since=since)
            (self.lib.folder(uid) / "peaks.json").unlink(missing_ok=True)
        if live:
            live.start()
        self.rec, self.live, self.rec_uid, self.rec_lines, self.call_gone = recorder, live, uid, [], 0.0
        self._deaf = time.monotonic() + 60
        self._set_prompt({})
        self.ticker.start()
        self.recordingChanged.emit()
        self.linesChanged.emit()
        self.changed.emit()

    def _woke(self):
        """The computer slept in the middle of a recording. Streams do not survive that, so open them again."""
        if self.rec:
            self.call_gone = 0.0
            self.say("woke") if self.rec.switch(self._chosen) else self.warn("device_lost")

    def _stay_awake(self):
        system.stay_awake(bool(self.rec or self.job))

    def _heard(self, uid, kind, row):
        if uid != self.rec_uid or not self.rec:
            return
        if any(a < row["end"] and b > row["start"] for a, b in self.rec.quiet):
            return
        names = self.names()
        self.rec_lines = sorted([*self.rec_lines, row | {"clock": clock(row["start"]), "speaker": names["me"] if kind == audio.MIC else names["them"], "voice": 0 if kind == audio.MIC else 1}],
                                key=lambda r: r["start"])
        self.linesChanged.emit()

    @Slot()
    def togglePause(self):
        if self.rec:
            self.rec.pause(not self.rec.paused)
            self.recordingChanged.emit()

    @Slot()
    def toggleOffRecord(self):
        if self.rec:
            self.rec.go_off_record(not self.rec.off_record)
            self.recordingChanged.emit()

    @Slot()
    def hushBack(self):
        if self.rec:
            start, end = self.rec.hush_back(30)
            self.rec_lines = [r for r in self.rec_lines if r["end"] <= start or r["start"] >= end]
            self.linesChanged.emit()
            self.say("hushed_30")

    @Slot(bool)
    def finish(self, process=True, asked=True):
        """asked: the user ended it, so the meeting opens. Otherwise the window decides, for somebody may be reading another one."""
        if not self.rec:
            return
        rec, live, uid, lines = self.rec, self.live, self.rec_uid, self.rec_lines
        length = rec.stop()
        self.rec = self.live = None
        self.rec_uid, self.rec_lines = "", []
        self.ticker.stop()
        if live:
            live.finish(drop=True)
        ready = process and bool(self.speech_model())
        try:
            with self.lib.lock, self.lib.db:
                self.lib.db.executemany("INSERT INTO quiet VALUES (?,?,?)", [(uid, a, b) for a, b in rec.quiet])
            self.lib.set_segments(uid, (self.lib.segments(uid) if rec.first else []) + [{k: r[k] for k in ("start", "end", "speaker", "text")} for r in lines])
            self.lib.update(uid, duration=length, state="waiting" if self.speech_model() else "ready")
        except sqlite3.OperationalError as exc:          # a full disk. The sound is there and is picked up at the next start
            ready = False
            self.warn(self.explain(exc) if self.explain(exc) == "disk" else "disk_recording")
        self._copy_soon(uid)
        if process and not asked:
            self.ended.emit(uid)
        self._set_prompt({})
        self.unpair()
        self.recordingChanged.emit()
        self.linesChanged.emit()
        self.levelChanged.emit()
        self.changed.emit()
        if process and asked:
            self.open(uid)
        if ready:
            self.transcribe(uid)
        elif process:
            self.say("speech_model_missing")

    def _resume(self):
        """Pick up meetings that were cut off by a crash or a closed window."""
        for row in self.lib.list():
            uid, folder = row["id"], self.lib.folder(row["id"])
            if row["state"] in ("ready", "failed") or not self._idle(uid):
                continue
            if row["state"] == "writing":
                self.lib.update(uid, state="ready")
                if self.notes_model():
                    self.writeNotes(uid)
                continue
            source = folder / ".source"
            if source.exists():          # an import that never finished
                path = Path(source.read_text(encoding="utf-8"))
                if path.is_file():
                    self._bring(uid, path)
                    continue
                source.unlink()
            length = audio.duration(folder)
            self.lib.update(uid, duration=length or row["duration"], state="ready" if length or row["spoken"] else "failed")
            if length and self.speech_model():
                self.lib.update(uid, state="waiting")
                self.transcribe(uid)
        self.changed.emit()

    # Calls and calendar ----------------------------------------------------------------

    def _watch(self):
        """Offer to record when a call starts and to finish when it ends."""
        if self.rec and self._deaf and (self.rec.heard or self.rec.paused or self.rec.off_record or time.monotonic() > self._deaf):
            if not (self.rec.heard or self.rec.paused or self.rec.off_record):
                self.warn("hears_nothing")          # better now than after an hour
            self._deaf = 0
        if not self.setting("detect"):
            return
        if not detect.supported():
            return None if self.rec else self._remind()
        if self.rec:
            # Our own recording also uses the microphone, so only other apps count.
            call = detect.current_call()
            if call and not self.rec_platform:
                self.rec_platform = call
                self.lib.update(self.rec_uid, platform=call)
            if call or not self.rec_platform or not self.setting("auto_stop"):
                self.call_gone = 0.0
                if self._prompt.get("kind") == "ended":
                    self._set_prompt({})
            elif self.call_gone >= 0:
                self.call_gone = self.call_gone or time.monotonic()
                away = time.monotonic() - self.call_gone
                if away > 75:
                    self.finish(True, False)
                elif away > 12 and not self._prompt:
                    self._set_prompt({"kind": "ended", "text": self._text["call_ended"]})
            return
        call = detect.current_call()
        if call and call != self.seen_call and self.setting("auto_record") and self.speech_model():
            self.record("", call)
            self.say("auto_recording", call)
        elif call and call != self.seen_call:
            self._set_prompt({"kind": "started", "text": self._text["call_started"].format(call), "platform": call})
        elif not call:
            self._remind()
        self.seen_call = call

    def _planned(self, before, after):
        """The meeting in the calendar that began at most before seconds ago, or begins within after seconds."""
        now = datetime.now().astimezone()
        near = [e | {"away": (datetime.fromisoformat(e["start"]) - now).total_seconds()} for e in self._upcoming]
        return min((e for e in near if -before <= e["away"] <= after), key=lambda e: abs(e["away"]), default=None)

    def _remind(self):
        """No call yet, but one is planned for now."""
        event = self._planned(120, 60)
        if event and event["title"] and event["start"] != self._told_event:
            self._told_event = event["start"]
            self._set_prompt({"kind": "started", "text": self._text["event_now"].format(event["title"]), "platform": event["platform"], "event": event["start"]})
        elif self._prompt and not (event and self._prompt.get("event") == event["start"]):
            self._set_prompt({})

    def _set_prompt(self, value):
        if value != self._prompt:
            self._prompt = value
            self.promptChanged.emit()

    @Property("QVariantMap", notify=promptChanged)
    def prompt(self):
        return {"kind": "", "text": "", "platform": ""} | self._prompt

    @Slot()
    def dismissPrompt(self):
        if self._prompt.get("kind") == "ended":
            self.call_gone = -1.0
        self._set_prompt({})

    @Property("QVariantList", notify=upcomingChanged)
    def upcoming(self):
        rows = []
        begun = datetime.now().astimezone() - timedelta(minutes=45)
        for event in [e for e in self._upcoming if datetime.fromisoformat(e["start"]) > begun][:4]:
            moment = datetime.fromisoformat(event["start"]).astimezone()
            rows.append(event | {"day": self._day(moment) if moment.date() <= datetime.now().astimezone().date() else moment.strftime("%d/%m"), "time": moment.strftime("%H:%M")})
        return rows

    @Slot()
    def refreshCalendar(self, quiet=False):
        address = self.setting("calendar")
        if not address:
            self._upcoming = []
            return self.upcomingChanged.emit()
        self._read_calendar(lambda: meetings.fetch(address), quiet)

    @Slot(QUrl)
    def openCalendar(self, source):
        self._read_calendar(lambda: Path(source.toLocalFile()).read_bytes())

    def _read_calendar(self, load, quiet=False):
        def go():
            try:
                rows = meetings.events(load())
                self.on_main(lambda: (setattr(self, "_upcoming", rows), self.upcomingChanged.emit()))
            except Exception:
                return None if quiet else self.on_main(lambda: self.say("calendar"))
        threading.Thread(target=go, daemon=True).start()

    @Slot(str, str)
    def join(self, link, title=""):
        try:
            platform = meetings.platform_of(link)
        except ValueError as exc:
            return self.say(str(exc))
        QDesktopServices.openUrl(QUrl(link))
        self.record(title, platform)

    # People from the browser extension -----------------------------------------------------

    @Property("QVariantMap", notify=pairingChanged)
    def pairing(self):
        return {"code": "", "uid": "", "seen": 0} | self._pairing

    @Slot(str, str)
    def pair(self, uid, link):
        try:
            room = meeting_room(link)
        except ValueError as exc:
            return self.say(str(exc) if str(exc) in ("bad_link", "bad_room") else "bad_link")
        self.unpair()

        def receive(names):
            self.lib.add_people(uid, names)
            self.on_main(lambda: (self._pairing.update(seen=len(names)), self.pairingChanged.emit(), self.meetingChanged.emit()))
        self.bridge = RosterBridge(room, receive)
        self._pairing = {"code": self.bridge.code, "uid": uid, "seen": 0}
        self.pairingChanged.emit()

    @Slot()
    def unpair(self):
        if self.bridge:
            self.bridge.close()
            self.bridge = None
        self._pairing = {}
        self.pairingChanged.emit()

    @Slot()
    def showExtension(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.extension_dir())))

    # Models ---------------------------------------------------------------------------------

    @Property("QVariantList", notify=modelsChanged)
    def models(self):
        rows, notes_id, speech_id = [], self.notes_model(), self.speech_model()
        for model in catalog.MODELS.values():
            state = self.downloads.get(model.id)
            rows.append({"id": model.id, "kind": model.kind, "name": model.name, "license": model.license, "size": f"{model.size / 1e9:.1f} GB" if model.size > 9e8 else f"{model.size / 1e6:.0f} MB",
                         "installed": catalog.installed(model.id), "busy": state is not None, "progress": state["done"] if state else 0.0,
                         "note": self._text["parakeet_note"] if model.id == speech.PARAKEET else "",
                         "used": model.id in (notes_id, speech_id), "fit": self._text[hardware.verdict(model.id, self._memory())]})
        return rows

    def _memory(self):
        if not hasattr(self, "_gb"):
            # Asking the graphics driver takes almost a second, so the last answer is used and checked in the background.
            kept = self.store.value("gpu_gb")
            self._gb, self._gpu = hardware.memory_gb(), hardware.nvidia_gb() if kept is None else float(kept)
            if kept is None:
                self.store.setValue("gpu_gb", self._gpu)
            else:
                threading.Thread(target=lambda: (now := hardware.nvidia_gb()) and self.on_main(lambda: self.store.setValue("gpu_gb", now)), daemon=True).start()
        return self._gb

    @Property("QVariantMap", notify=modelsChanged)
    def setup(self):
        memory = self._memory()
        wanted = [catalog.ENGINE.id, *reversed(hardware.recommend(memory, self._gpu)), "voices"]
        if self.speech_model():
            wanted.remove(hardware.recommend(memory, self._gpu)[1])
        if self.notes_model():
            wanted.remove(hardware.recommend(memory, self._gpu)[0])
        missing = [i for i in wanted if not catalog.installed(i)]
        total = sum(catalog.MODELS[i].size for i in missing)
        done = sum(self.downloads[i]["done"] * catalog.MODELS[i].size for i in missing if i in self.downloads)
        return {"ready": bool(self.speech_model() and self.notes_model()), "missing": missing, "busy": any(i in self.downloads for i in missing),
                "size": f"{total / 1e9:.1f} GB", "progress": done / total if total else 1.0, "memory": round(memory),
                "parts": [{"name": catalog.MODELS[i].name, "job": self._text["job_" + catalog.MODELS[i].kind]} for i in missing]}

    @Slot()
    def getRecommended(self):
        for model in self.setup["missing"]:
            self.download(model)

    @Slot(str)
    def download(self, model_id):
        if model_id not in catalog.MODELS or model_id in self.downloads or catalog.installed(model_id):
            return
        if shutil.disk_usage(self.lib.root).free < catalog.MODELS[model_id].size * 1.1:
            return self.say("disk")
        state = self.downloads[model_id] = {"done": 0.0, "stop": threading.Event()}
        last = [0.0]

        def report(done, total):
            state["done"] = done / total if total else 0
            if time.monotonic() - last[0] > 0.25:
                last[0] = time.monotonic()
                self.on_main(self.modelsChanged.emit)

        def go():
            code = ""
            try:
                catalog.install(model_id, report, state["stop"].is_set)
            except catalog.Cancelled:
                pass
            except Exception as exc:
                code = self.explain(exc)

            def end():
                self.downloads.pop(model_id, None)
                self.modelsChanged.emit()
                if code:
                    self.say(code)
            self.on_main(end)
        threading.Thread(target=go, daemon=True).start()
        self.modelsChanged.emit()

    @Slot(str)
    def cancelDownload(self, model_id):
        for key, state in self.downloads.items():
            if model_id in ("", key):
                state["stop"].set()

    @Slot(str)
    def useModel(self, model_id):
        self.set("notes_model" if catalog.MODELS[model_id].kind == "notes" else "speech_model", model_id)

    @Slot(str)
    def removeModel(self, model_id):
        if self.job or self.rec:
            return
        self.engine.stop()
        speech.unload()
        catalog.remove(model_id)
        self.modelsChanged.emit()

    # Privacy and integrations ------------------------------------------------------------------

    @Slot(result="QVariantList")
    def ledger(self):
        rows = []
        for entry in net.history():
            moment = datetime.fromtimestamp(entry["at"]).astimezone()
            rows.append({"when": f"{self._day(moment)} {moment:%H:%M}", "host": entry["host"], "why": self._text.get(entry["purpose"], entry["purpose"])})
        return rows

    @Slot()
    def copyMcp(self):
        database = str(self.lib.path)
        if getattr(sys, "frozen", False):
            config = {"command": sys.executable, "args": ["--share", "--db", database, "mcp"]}
        else:
            config = {"command": sys.executable, "args": ["-m", "hush.share", "--db", database, "mcp"], "cwd": str(Path(__file__).resolve().parent.parent)}
        if self.setting("mcp_changes"):
            config["args"].append("--allow-changes")
        self.copy(json.dumps({"mcpServers": {"hush": config}}, indent=2))

    def _drop_old_audio(self):
        """Recordings older than the user wants to keep go. Transcript and notes stay."""
        days = int(self.setting("audio_days")) if self.setting("audio_days").isdigit() else 0
        before = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        for row in self.lib.list():
            folder = self.lib.folder(row["id"])
            if days and row["created"] < before and row["state"] == "ready" and row["spoken"] and self._idle(row["id"]):
                # A meeting of last year may have been imported, or recorded on, today.
                if all(datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d %H:%M:%S") < before for p in audio.tracks(folder)):
                    audio.drop(folder)

    def _daily(self):
        """Look for a new version once a day, if the user wants that. The ledger shows it."""
        self._drop_old_audio()
        self._sweep()
        if self._to_copy or self._to_drop:
            self._write_copies()
        if self.setting("calendar"):
            self.refreshCalendar(True)
        before = (datetime.now(timezone.utc) - timedelta(days=BIN_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
        for row in self.lib.list(binned=True):
            if row["binned"] < before:
                self.erase(row["id"])
        if self.setting("updates") and time.time() - float(self.store.value("update_checked", 0) or 0) > 86400:
            self.checkUpdate(True)

    @Property("QVariantMap", notify=updateChanged)
    def update(self):
        return self._update | {"can": system.installed()}

    def _set_update(self, **values):
        self._update = self._update | values
        self.updateChanged.emit()

    @Slot()
    @Slot(bool)
    def checkUpdate(self, quiet=False):
        def go():
            try:
                found = system.newest()
            except Exception:
                return None if quiet else self.on_main(lambda: self.say("network_down"))
            self.on_main(lambda: done(found))

        def done(found):
            self.store.setValue("update_checked", time.time())
            if self._update["state"] != "loading":
                self._found = found
                self._set_update(state="found" if found else "", version=found.get("version", ""))
            if not quiet:
                self.say("update_new", found["version"]) if found else self.say("update_none", __version__)
        threading.Thread(target=go, daemon=True).start()

    @Slot()
    def installUpdate(self):
        """Download, verify and hand over to the installer. Without an installer, open the download page."""
        if self._update["state"] != "found":
            return
        if not system.installed() or not self._found["url"] or not self._found["sha256"]:
            return QDesktopServices.openUrl(QUrl(system.PAGE)) and None
        if self.rec or self.job:
            return self.say("update_busy")
        self._set_update(state="loading", progress=0.0)
        last = [0.0]

        def report(done):
            if time.monotonic() - last[0] > 0.25:
                last[0] = time.monotonic()
                self.on_main(lambda: self._set_update(progress=done))

        def go():
            try:
                path = system.fetch(self._found, report, lambda: self.closing)
            except Exception as exc:
                code = self.explain(exc)
                return self.on_main(lambda: (self._set_update(state="found"), self.say(code)))
            self.on_main(lambda: finish(path))

        def finish(path):
            if self.rec or self.job:
                self._set_update(state="found")
                return self.say("update_busy")
            system.run_setup(path)
            QGuiApplication.exit(0)
        threading.Thread(target=go, daemon=True).start()

    @Slot()
    def showLog(self):
        path = system.log_path()
        if not path.exists():
            return self.say("log_empty")
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    @Slot()
    def showLicences(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.assets("licences.txt") if paths.assets("licences.txt").exists() else paths.assets("..", "LICENSE"))))

    # Shortcuts from any app ------------------------------------------------------------------------

    def _listen_shortcuts(self):
        for key in self.shortcuts:
            key.stop()
            key.join(2)
        self.shortcuts = []
        if not self.setting("shortcuts") or not dictate.supported() or not self.resident:
            return

        def quietly(action):
            return lambda: self.on_main(lambda: self.rec and action())
        for choice, action in ((dictate.RECORD, lambda: self.on_main(lambda: self.finish(True) if self.rec else self.record("", ""))),
                               (dictate.OFF_RECORD, quietly(self.toggleOffRecord)), (dictate.HUSH_BACK, quietly(self.hushBack))):
            key = dictate.Hotkey(action, (choice,))
            key.start()
            self.shortcuts.append(key)

    @Property("QVariantList", notify=settingsChanged)
    def shortcutList(self):
        for key in self.shortcuts:
            key.ready.wait(1)
        rows = zip(("record", "off_record", "hush_30"), (dictate.RECORD, dictate.OFF_RECORD, dictate.HUSH_BACK), self.shortcuts or [None] * 3)
        return [{"text": self._text[name], "keys": choice[0], "taken": bool(key and not key.ok)} for name, choice, key in rows]

    # Dictation -----------------------------------------------------------------------------------

    def _listen_hotkey(self, on):
        if self.hotkey:
            self.hotkey.stop()
            self.hotkey.join(2)
            self.hotkey = None
        if on and dictate.supported():
            self.hotkey = dictate.Hotkey(lambda: self.on_main(self.toggleDictation))
            self.hotkey.start()
            self.hotkey.ready.wait(2)
            if not self.hotkey.ok:
                self.hotkey = None
                self.store.setValue("dictation", False)
                self.say("hotkey")
            self.settingsChanged.emit()

    @Property(str, notify=dictationChanged)
    def dictation(self):
        return self._dictation

    @Slot()
    def toggleDictation(self):
        import numpy as np
        import sounddevice as sd
        if self._dictation == "typing":
            return
        if self._dictation == "dictating":
            self._mic.close()
            blocks, self._dictation = self._spoken, "typing"
            self.dictationChanged.emit()

            def go():
                code = ""
                try:
                    samples = np.concatenate(blocks).astype(np.float32).reshape(-1) / 32768 if blocks else np.zeros(0, np.float32)
                    rows, heard = speech.transcribe(samples, speech.live_model(self.speech_model()), self.setting("language"), self.setting("vocabulary"))
                    text = " ".join(r["text"] for r in rows)
                    if self.setting("fluent") and heard in ("id", "en"):
                        text = fluent(text)
                    if text:
                        dictate.type_text(text + " ")
                except Exception as exc:
                    code = self.explain(exc)
                self.on_main(lambda: (setattr(self, "_dictation", ""), self.dictationChanged.emit(), code and self.say(code)))
            threading.Thread(target=go, daemon=True).start()
            return
        if not self.speech_model():
            return self.say("speech_model_missing")
        self._spoken = []
        try:
            self._mic = sd.InputStream(samplerate=audio.RATE, channels=1, dtype="int16", callback=lambda data, *_: self._spoken.append(data.copy()))
            self._mic.start()
        except Exception:
            return self.say("device")
        self._dictation = "dictating"
        self.dictationChanged.emit()

    # Leaving --------------------------------------------------------------------------------------

    @Slot()
    def shutdown(self):
        if self.closing:
            return
        self.closing = True
        self.watch.stop()
        if self.rec:
            self.finish(False)
        for state in self.downloads.values():
            state["stop"].set()
        if self.job:
            self.job.stop.set()
        self.jobs.put(None)
        self.unpair()
        self._listen_hotkey(False)
        for key in self.shortcuts:
            key.stop()
        if self._to_copy or self._to_drop:
            self._write_copies()
        self.copier.stop()
        if self.resident:
            system.stay_awake(False)
        self.engine.close()
        self.worker.join(4)
        self.lib.close()
