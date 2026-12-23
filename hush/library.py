"""Meetings on disk: SQLite for text, one folder per meeting for audio."""
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil
import sqlite3
import threading
from uuid import uuid4

SCHEMA = 2
STAMP = re.compile(r"^\[(?:(\d+):)?(\d+):(\d\d)\]\s*(?:([^·\n]{1,60}?) · )?(.*)$")
WORD = re.compile(r"\w+", re.UNICODE)


def clock(seconds):
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    return f"{hours}:{rest // 60:02}:{rest % 60:02}" if hours else f"{rest // 60:02}:{rest % 60:02}"


def seconds(stamp):
    total = 0
    for part in stamp.split(":"):
        total = total * 60 + int(part)
    return total


def parse_transcript(text):
    """Turn '[mm:ss] Name · words' lines, plain lines included, into segments."""
    rows, last = [], 0.0
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        match = STAMP.match(line)
        if match:
            hours, minutes, secs, speaker, words = match.groups()
            last = int(hours or 0) * 3600 + int(minutes) * 60 + int(secs)
            rows.append({"start": float(last), "speaker": speaker or "", "text": words})
        else:
            rows.append({"start": float(last), "speaker": "", "text": line})
    for row, following in zip(rows, rows[1:] + [None]):
        row["end"] = max(row["start"], following["start"]) if following else row["start"] + 5
    return [r for r in rows if r["text"]]


def render_transcript(segments):
    return "\n".join(f"[{clock(s['start'])}] " + (f"{s['speaker']} · " if s["speaker"] else "") + s["text"]
                     for s in segments)


class Library:
    """Safe to use from worker threads: one connection, one lock."""

    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "library.sqlite3"
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self._migrate()

    def close(self):
        with self.lock:
            self.db.close()

    # Schema ------------------------------------------------------------------

    def _migrate(self):
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version >= SCHEMA:
            return
        legacy = self.db.execute("SELECT 1 FROM sqlite_master WHERE name='meetings'").fetchone()
        if legacy:
            copy = sqlite3.connect(self.root / "library.v1-backup.sqlite3")
            with copy:
                self.db.backup(copy)
            copy.close()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            for statement in (
                """CREATE TABLE IF NOT EXISTS meetings (id TEXT PRIMARY KEY, title TEXT, platform TEXT,
                   created TEXT DEFAULT CURRENT_TIMESTAMP, transcript TEXT DEFAULT '', notes TEXT DEFAULT '')""",
                "CREATE TABLE IF NOT EXISTS questions (meeting TEXT NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL)",
                "CREATE TABLE IF NOT EXISTS roster (meeting TEXT, name TEXT, PRIMARY KEY(meeting,name))",
                """CREATE TABLE segments (id INTEGER PRIMARY KEY, meeting TEXT NOT NULL, start REAL NOT NULL,
                   end REAL NOT NULL, speaker TEXT NOT NULL DEFAULT '', text TEXT NOT NULL)""",
                "CREATE INDEX segments_meeting ON segments(meeting, start)",
                """CREATE TABLE tasks (id INTEGER PRIMARY KEY, meeting TEXT NOT NULL, text TEXT NOT NULL,
                   owner TEXT NOT NULL DEFAULT '', due TEXT NOT NULL DEFAULT '', at REAL, done INTEGER NOT NULL DEFAULT 0)""",
                "CREATE TABLE quiet (meeting TEXT NOT NULL, start REAL NOT NULL, end REAL NOT NULL)",
                "CREATE VIRTUAL TABLE search USING fts5(meeting UNINDEXED, kind UNINDEXED, ref UNINDEXED, body, tokenize='unicode61 remove_diacritics 2')",
                "ALTER TABLE meetings ADD COLUMN folder TEXT NOT NULL DEFAULT ''",
                "ALTER TABLE meetings ADD COLUMN duration REAL NOT NULL DEFAULT 0",
                "ALTER TABLE meetings ADD COLUMN jottings TEXT NOT NULL DEFAULT ''",
                "ALTER TABLE meetings ADD COLUMN state TEXT NOT NULL DEFAULT 'ready'",
                "ALTER TABLE meetings ADD COLUMN stale INTEGER NOT NULL DEFAULT 0",
                "ALTER TABLE questions ADD COLUMN sources TEXT NOT NULL DEFAULT '[]'",
            ):
                self.db.execute(statement)
            for row in self.db.execute("SELECT id, transcript FROM meetings").fetchall():
                self._write_segments(row["id"], parse_transcript(row["transcript"] or ""))
                self._index(row["id"])
            self.db.execute(f"PRAGMA user_version={SCHEMA}")

    def _index(self, uid):
        self.db.execute("DELETE FROM search WHERE meeting=?", (uid,))
        row = self.db.execute("SELECT title, notes, jottings FROM meetings WHERE id=?", (uid,)).fetchone()
        if not row:
            return
        self.db.execute("INSERT INTO search VALUES (?,?,?,?)",
                        (uid, "notes", 0, "\n".join(filter(None, (row["title"], row["notes"], row["jottings"])))))
        self.db.execute("INSERT INTO search SELECT meeting,'segment',id,speaker||' '||text FROM segments WHERE meeting=?", (uid,))

    def _write_segments(self, uid, segments):
        self.db.execute("DELETE FROM segments WHERE meeting=?", (uid,))
        self.db.executemany("INSERT INTO segments(meeting,start,end,speaker,text) VALUES (?,?,?,?,?)",
                            [(uid, s["start"], s["end"], s.get("speaker", ""), s["text"]) for s in segments])
        # The flat text column stays in step for scripts and the MCP server.
        self.db.execute("UPDATE meetings SET transcript=? WHERE id=?", (render_transcript(segments), uid))

    # Meetings ----------------------------------------------------------------

    def folder(self, uid):
        return self.root / uid

    def new(self, title, platform="", state="ready", folder=""):
        uid = uuid4().hex
        self.folder(uid).mkdir()
        with self.lock, self.db:
            self.db.execute("INSERT INTO meetings(id,title,platform,state,folder) VALUES (?,?,?,?,?)",
                            (uid, title, platform, state, folder))
            self._index(uid)
        return uid

    def get(self, uid):
        with self.lock:
            row = self.db.execute("SELECT * FROM meetings WHERE id=?", (uid,)).fetchone()
        return dict(row) if row else None

    def update(self, uid, **fields):
        allowed = {"title", "notes", "jottings", "folder", "duration", "state", "stale", "platform"}
        if not fields or not fields.keys() <= allowed:
            raise ValueError("unknown field")
        with self.lock, self.db:
            self.db.execute(f"UPDATE meetings SET {','.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), uid))
            if fields.keys() & {"title", "notes", "jottings"}:
                self._index(uid)

    def delete(self, uid):
        if not self.get(uid):
            return
        with self.lock, self.db:
            for table in ("segments", "tasks", "quiet", "questions", "roster", "search"):
                self.db.execute(f"DELETE FROM {table} WHERE meeting=?", (uid,))
            self.db.execute("DELETE FROM meetings WHERE id=?", (uid,))
        shutil.rmtree(self.folder(uid), ignore_errors=True)

    def list(self, query="", folder=None, limit=500):
        sql, args = "SELECT id,title,platform,created,folder,duration,state,notes,length(transcript) AS spoken FROM meetings", []
        where = []
        if query.strip():
            terms = [w for w in WORD.findall(query)]
            if not terms:
                return []
            match = " ".join(f'"{t}"*' for t in terms)
            where.append("(id IN (SELECT meeting FROM search WHERE search MATCH ?) OR platform LIKE ?)")
            args += [match, f"%{query.strip()}%"]
        if folder:
            where.append("folder=?")
            args.append(folder)
        if where:
            sql += " WHERE " + " AND ".join(where)
        with self.lock:
            return [dict(r) for r in self.db.execute(sql + " ORDER BY created DESC, rowid DESC LIMIT ?", (*args, limit))]

    def folders(self):
        with self.lock:
            return [r[0] for r in self.db.execute("SELECT DISTINCT folder FROM meetings WHERE folder<>'' ORDER BY folder COLLATE NOCASE")]

    def interrupted(self):
        with self.lock:
            return [r[0] for r in self.db.execute("SELECT id FROM meetings WHERE state='recording'")]

    # Transcript --------------------------------------------------------------

    def segments(self, uid):
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "SELECT id,start,end,speaker,text FROM segments WHERE meeting=? ORDER BY start,id", (uid,))]

    def set_segments(self, uid, segments):
        with self.lock, self.db:
            self._write_segments(uid, sorted(segments, key=lambda s: s["start"]))
            self._index(uid)

    def add_segment(self, uid, segment):
        self.set_segments(uid, self.segments(uid) + [segment])

    def edit_segment(self, uid, segment_id, text):
        rows = self.segments(uid)
        for row in rows:
            if row["id"] == segment_id:
                row["text"] = text.strip()
        self.set_segments(uid, [r for r in rows if r["text"]])

    def rename_speaker(self, uid, old, new):
        rows = self.segments(uid)
        for row in rows:
            if row["speaker"] == old:
                row["speaker"] = new
        self.set_segments(uid, rows)

    def quiet(self, uid):
        with self.lock:
            return [dict(r) for r in self.db.execute("SELECT start,end FROM quiet WHERE meeting=? ORDER BY start", (uid,))]

    def hush(self, uid, start, end):
        """Forget what was said between start and end. The caller silences the audio."""
        rows = self.segments(uid)
        kept = [r for r in rows if r["end"] <= start or r["start"] >= end]
        with self.lock, self.db:
            self.db.execute("INSERT INTO quiet VALUES (?,?,?)", (uid, start, end))
            self.db.execute("DELETE FROM tasks WHERE meeting=? AND at>=? AND at<?", (uid, int(start), end))
            self._write_segments(uid, kept)
            self.db.execute("UPDATE meetings SET stale=1 WHERE id=? AND notes<>''", (uid,))
            self._index(uid)
        return len(rows) - len(kept)

    # Tasks, questions, people --------------------------------------------------

    def set_tasks(self, uid, tasks):
        with self.lock, self.db:
            self.db.execute("DELETE FROM tasks WHERE meeting=?", (uid,))
            self.db.executemany("INSERT INTO tasks(meeting,text,owner,due,at,done) VALUES (?,?,?,?,?,?)",
                                [(uid, t["text"], t.get("owner", ""), t.get("due", ""), t.get("at"), int(t.get("done", False))) for t in tasks])

    def tasks(self, uid=None, open_only=False):
        sql = "SELECT t.*, m.title, m.created FROM tasks t JOIN meetings m ON m.id=t.meeting WHERE 1"
        args = []
        if uid:
            sql += " AND t.meeting=?"
            args.append(uid)
        if open_only:
            sql += " AND t.done=0"
        with self.lock:
            return [dict(r) for r in self.db.execute(sql + " ORDER BY t.done, m.created DESC, t.id", args)]

    def questions(self, scope):
        with self.lock:
            return [dict(r) for r in self.db.execute("SELECT rowid AS id,question,answer,sources FROM questions WHERE meeting=? ORDER BY rowid", (scope,))]

    def remember(self, scope, question, answer, sources="[]"):
        with self.lock, self.db:
            self.db.execute("INSERT INTO questions(meeting,question,answer,sources) VALUES (?,?,?,?)", (scope, question, answer, sources))

    def forget_questions(self, scope):
        with self.lock, self.db:
            self.db.execute("DELETE FROM questions WHERE meeting=?", (scope,))

    def add_people(self, uid, names):
        with self.lock, self.db:
            self.db.executemany("INSERT OR IGNORE INTO roster VALUES (?,?)", [(uid, n) for n in names])

    def people(self, uid):
        with self.lock:
            return [r[0] for r in self.db.execute("SELECT name FROM roster WHERE meeting=? ORDER BY name COLLATE NOCASE", (uid,))]

    # Retrieval -----------------------------------------------------------------

    def matching_segments(self, terms, uid=None, folder=None, limit=24):
        """Best transcript lines for any of the terms, ranked by BM25."""
        if not terms:
            return []
        sql = """SELECT s.id, s.meeting, s.start, bm25(search) AS score FROM search JOIN segments s ON s.id=search.ref
                 JOIN meetings m ON m.id=s.meeting WHERE search MATCH ? AND kind='segment'"""
        args = [" OR ".join(f'"{t}"*' for t in terms)]
        if uid:
            sql += " AND s.meeting=?"
            args.append(uid)
        if folder:
            sql += " AND m.folder=?"
            args.append(folder)
        with self.lock:
            return [dict(r) for r in self.db.execute(sql + " ORDER BY score LIMIT ?", (*args, limit))]
