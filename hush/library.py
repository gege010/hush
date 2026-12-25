"""Meetings on disk: SQLite for text, one folder per meeting for audio."""
from array import array
from pathlib import Path
import re
import shutil
import sqlite3
import threading
from uuid import uuid4

SCHEMA = 4
GONE = ".erased"          # a meeting folder that is deleted as soon as nothing holds its files any more
# The search index can also overwrite deleted words by itself ('secure-delete'), but in SQLite 3.42 that breaks the index sooner or later.
INDEX = "CREATE VIRTUAL TABLE search USING fts5(meeting UNINDEXED, kind UNINDEXED, ref UNINDEXED, body, tokenize='unicode61 remove_diacritics 2')"
STAMP = re.compile(r"^\[(?:(\d+):)?(\d+):(\d\d)\]\s*(?:([^·\n]{1,60}?) · )?(.*)$")
WORD = re.compile(r"\w+", re.UNICODE)
CITED = re.compile(r"\[(\d+(?::\d\d){1,2})\]")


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


FILLERS = re.compile(r"(?:u+m+|u+h+|u+h+m+|e+h+m*|e+m{2,}|h+m+|m{2,}|a+h+m+)\Z", re.I)
STUTTERS = set("""yang di ke dan kita saya aku kami untuk dengan jadi kalau karena dari akan bisa tapi atau pada adalah
the a an i we you it is and to of in he she they but so my for if with are was can will i'm it's we're""".split())


def fluent(text):
    """The same words without um, eh and small words said twice. Only for Indonesian and English: "um" is a real word elsewhere."""
    out = []
    for word in text.split():
        core = word.strip(",.;:!?…-\"'()").lower()
        if FILLERS.match(core):
            if out and word[-1] in ".?!":
                out[-1] = out[-1].rstrip(",") + (word[-1] if out[-1][-1] not in ".?!" else "")
            elif out:
                out[-1] = out[-1].rstrip(",") or out[-1]
        elif out and core in STUTTERS and out[-1].strip(",.…-").lower() == core and out[-1][-1] not in ".?!":
            out[-1] = out[-1][0] + word[1:]
        else:
            out.append(word)
    if not out:
        return text          # nothing but "hmm" is still something that was said
    out[0] = out[0][0].upper() + out[0][1:] if text.lstrip()[:1].isupper() else out[0]
    return " ".join(out)


def without(markdown, start, end, lost):
    """Notes without what was said between start and end: lines that point there, and sentences with words said only there."""
    out = []
    for line in markdown.splitlines():
        stamps = [seconds(s) for s in CITED.findall(line)]
        told = lost & set(WORD.findall(line.lower()))
        # The model may point at a line close by, so words that were said only there count too.
        if any(int(start) <= s < end for s in stamps) or stamps and told:
            continue
        if told and line.startswith("#"):
            line = " ".join(w for w in line.split() if not lost & set(WORD.findall(w.lower())))
        elif told:
            line = " ".join(s for s in re.split(r"(?<=[.!?])\s+", line) if not lost & set(WORD.findall(s.lower())))
        if line.strip("# ") or not told:
            out.append(line)
    # A heading whose lines are all gone goes too.
    kept = [l for i, l in enumerate(out) if not l.startswith("#") or next((n for n in out[i + 1:] if n.strip()), "#")[0] != "#"]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()


class Library:
    """Safe to use from worker threads: one connection, one lock."""

    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "library.sqlite3"
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA secure_delete=ON")          # deleted words are overwritten, not only unlinked
        self._migrate()
        self.sweep()

    def sweep(self):
        """Finish deletions that a player or another app held up."""
        for mark in self.root.glob(f"*/{GONE}"):
            self._clear(mark.parent)

    @staticmethod
    def _clear(folder):
        shutil.rmtree(folder, ignore_errors=True)
        if folder.exists():
            (folder / GONE).touch()

    def close(self):
        with self.lock:
            self.db.close()

    # Schema ------------------------------------------------------------------

    def _migrate(self):
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version >= SCHEMA:
            return
        if version == 3:
            return self._fourth()
        if version == 2:
            self._third()
            return self._fourth(backup=False)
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
                INDEX,
                "ALTER TABLE meetings ADD COLUMN folder TEXT NOT NULL DEFAULT ''",
                "ALTER TABLE meetings ADD COLUMN duration REAL NOT NULL DEFAULT 0",
                "ALTER TABLE meetings ADD COLUMN jottings TEXT NOT NULL DEFAULT ''",
                "ALTER TABLE meetings ADD COLUMN state TEXT NOT NULL DEFAULT 'ready'",
                "ALTER TABLE meetings ADD COLUMN stale INTEGER NOT NULL DEFAULT 0",
                "ALTER TABLE questions ADD COLUMN sources TEXT NOT NULL DEFAULT '[]'",
            ):
                self.db.execute(statement)
            for row in self.db.execute("SELECT id, transcript FROM meetings").fetchall():
                self.db.executemany("INSERT INTO segments(meeting,start,end,speaker,text) VALUES (?,?,?,?,?)",
                                    [(row["id"], s["start"], s["end"], s["speaker"], s["text"]) for s in parse_transcript(row["transcript"] or "")])
            self.db.execute("PRAGMA user_version=2")
        self._third(backup=False)
        self._fourth(backup=False)

    def _third(self, backup=True):
        """Third layout: notes can be brought back, voices can be remembered, deleted text leaves no trace, and the search
        index finds its own rows by number, so saving stays quick however large the library is."""
        if backup:
            self._keep_copy(2)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("ALTER TABLE meetings ADD COLUMN notes_before TEXT NOT NULL DEFAULT ''")
            self.db.execute("CREATE TABLE known_voices (name TEXT PRIMARY KEY, print BLOB NOT NULL)")
            self.db.execute("ALTER TABLE meetings ADD COLUMN number INTEGER NOT NULL DEFAULT 0")
            self.db.execute("UPDATE meetings SET number=rowid")
            self._new_index()
            self.db.execute("PRAGMA user_version=3")
        self.db.execute("VACUUM")

    def _new_index(self):
        self.db.execute("DROP TABLE IF EXISTS search")
        self.db.execute(INDEX)
        self.db.execute("INSERT INTO search(rowid,meeting,kind,ref,body) SELECT id,meeting,'segment',id,speaker||' '||text FROM segments")
        for row in self.db.execute("SELECT id FROM meetings").fetchall():
            self._index(row["id"])

    def _fourth(self, backup=True):
        """Fourth layout: a bin, recordings that go on later, and Markdown copies in a folder of the user's choice.
        The search index is made anew, because the third layout could break it."""
        if backup:
            self._keep_copy(3)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("ALTER TABLE meetings ADD COLUMN binned TEXT NOT NULL DEFAULT ''")          # when it was thrown away
            self.db.execute("ALTER TABLE meetings ADD COLUMN since REAL NOT NULL DEFAULT 0")          # sound after this still has to be transcribed
            self.db.execute("ALTER TABLE meetings ADD COLUMN copy TEXT NOT NULL DEFAULT ''")          # the Markdown file Hush wrote
            self.db.execute("ALTER TABLE meetings ADD COLUMN auto_title INTEGER NOT NULL DEFAULT 0")          # the model chose the title
            self._new_index()
            self.db.execute(f"PRAGMA user_version={SCHEMA}")

    def _keep_copy(self, version):
        copy = self.root / f"library.v{version}-backup.sqlite3"
        copy.unlink(missing_ok=True)
        self.db.execute("VACUUM INTO ?", (str(copy),))          # a clean copy, without remains of deleted text

    def _forget_in_backups(self, uid):
        """A safety copy must not keep what the user erased."""
        for path in self.root.glob("library.v*-backup.sqlite3"):
            copy = sqlite3.connect(path)
            try:
                copy.execute("PRAGMA secure_delete=ON")
                tables = {r[0] for r in copy.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                with copy:
                    copy.execute("DROP TABLE IF EXISTS search")          # made anew when the copy is ever used, and it may be broken
                    for table in ("segments", "tasks", "quiet", "questions", "roster"):
                        if table in tables:
                            copy.execute(f"DELETE FROM {table} WHERE meeting=?", (uid,))
                    copy.execute("DELETE FROM meetings WHERE id=?", (uid,))
                copy.execute("VACUUM")
            except sqlite3.Error:
                pass
            finally:
                copy.close()

    def _forget_answers(self, uid):
        """Answers about the meeting itself, and answers about a folder or everything that quote it or do not say what they quote."""
        self.db.execute("DELETE FROM questions WHERE meeting=? OR instr(sources, ?) OR sources='[]' AND (meeting='*' OR meeting LIKE 'folder:%')", (uid, uid))

    def _index(self, uid):
        """Title, notes and own notes. Their row is minus the meeting's number; a transcript line has the number of the line."""
        row = self.db.execute("SELECT number, title, notes, jottings FROM meetings WHERE id=?", (uid,)).fetchone()
        self.db.execute("DELETE FROM search WHERE rowid=?", (-row["number"],))
        self.db.execute("INSERT INTO search(rowid,meeting,kind,ref,body) VALUES (?,?,'notes',0,?)",
                        (-row["number"], uid, "\n".join(filter(None, (row["title"], row["notes"], row["jottings"])))))

    def _tidy(self):
        self.db.execute("INSERT INTO search(search) VALUES ('optimize')")          # rewrites the index without deleted words

    def _write_segments(self, uid, segments):
        self.db.execute("DELETE FROM search WHERE rowid IN (SELECT id FROM segments WHERE meeting=?)", (uid,))
        self.db.execute("DELETE FROM segments WHERE meeting=?", (uid,))
        self.db.executemany("INSERT INTO segments(meeting,start,end,speaker,text) VALUES (?,?,?,?,?)",
                            [(uid, s["start"], s["end"], s.get("speaker", ""), s["text"]) for s in segments])
        self.db.execute("INSERT INTO search(rowid,meeting,kind,ref,body) SELECT id,meeting,'segment',id,speaker||' '||text FROM segments WHERE meeting=?", (uid,))
        # The flat text column stays in step for scripts and the MCP server.
        self.db.execute("UPDATE meetings SET transcript=? WHERE id=?", (render_transcript(segments), uid))

    # Meetings ----------------------------------------------------------------

    def folder(self, uid):
        return self.root / uid

    def new(self, title, platform="", state="ready", folder=""):
        uid = uuid4().hex
        self.folder(uid).mkdir()
        with self.lock, self.db:
            self.db.execute("INSERT INTO meetings(id,title,platform,state,folder,number) VALUES (?,?,?,?,?,(SELECT coalesce(max(number),0)+1 FROM meetings))",
                            (uid, title, platform, state, folder))
            self._index(uid)
        return uid

    def get(self, uid):
        with self.lock:
            row = self.db.execute("SELECT * FROM meetings WHERE id=?", (uid,)).fetchone()
        return dict(row) if row else None

    def update(self, uid, **fields):
        allowed = {"title", "notes", "jottings", "folder", "duration", "state", "stale", "platform", "notes_before", "created", "binned", "since", "copy", "auto_title"}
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
            self._forget_answers(uid)
            self.db.execute("DELETE FROM search WHERE rowid IN (SELECT id FROM segments WHERE meeting=?) OR rowid=-(SELECT number FROM meetings WHERE id=?)", (uid, uid))
            for table in ("segments", "tasks", "quiet", "roster"):
                self.db.execute(f"DELETE FROM {table} WHERE meeting=?", (uid,))
            self.db.execute("DELETE FROM meetings WHERE id=?", (uid,))
            self._tidy()
        self._forget_in_backups(uid)
        self._clear(self.folder(uid))

    def list(self, query="", folder=None, limit=-1, binned=False):
        """Newest first. notes holds only the beginning, enough for a summary line."""
        sql, args = "SELECT id,title,platform,created,folder,duration,state,substr(notes,1,700) AS notes,length(transcript) AS spoken,binned FROM meetings", []
        where = ["binned<>''" if binned else "binned=''"]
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
        sql += " WHERE " + " AND ".join(where)
        with self.lock:
            return [dict(r) for r in self.db.execute(sql + " ORDER BY created DESC, rowid DESC LIMIT ?", (*args, limit))]

    def folders(self):
        with self.lock:
            return [r[0] for r in self.db.execute("SELECT DISTINCT folder FROM meetings WHERE folder<>'' AND binned='' ORDER BY folder COLLATE NOCASE")]

    # Transcript --------------------------------------------------------------

    def segments(self, uid):
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "SELECT id,start,end,speaker,text FROM segments WHERE meeting=? ORDER BY start,id", (uid,))]

    def set_segments(self, uid, segments):
        with self.lock, self.db:
            self._write_segments(uid, sorted(segments, key=lambda s: s["start"]))

    def edit_segment(self, uid, segment_id, text):
        """Change one line, or remove it when nothing is left. Only this line is touched, so it is quick in long meetings."""
        text = text.strip()
        with self.lock, self.db:
            self.db.execute("DELETE FROM search WHERE rowid IN (SELECT id FROM segments WHERE id=? AND meeting=?)", (segment_id, uid))
            if text:
                self.db.execute("UPDATE segments SET text=? WHERE id=? AND meeting=?", (text, segment_id, uid))
                self.db.execute("INSERT INTO search(rowid,meeting,kind,ref,body) SELECT id,meeting,'segment',id,speaker||' '||text FROM segments WHERE id=? AND meeting=?", (segment_id, uid))
            else:
                self.db.execute("DELETE FROM segments WHERE id=? AND meeting=?", (segment_id, uid))
            self.db.execute("UPDATE meetings SET transcript=? WHERE id=?", (render_transcript(self.segments(uid)), uid))

    def replace(self, uid, old, new):
        """Correct a misheard word everywhere in a meeting. Returns how often it was found."""
        pattern, count = re.compile(rf"(?<!\w){re.escape(old.strip())}(?!\w)", re.I), 0

        def fix(text):
            nonlocal count
            text, n = pattern.subn(lambda _: new.strip(), text)
            count += n
            return text
        row, rows = self.get(uid), self.segments(uid)
        for line in rows:
            line["text"] = fix(line["text"])
        fields = {key: fix(row[key] or "") for key in ("title", "notes", "jottings")}
        if count:
            self.set_segments(uid, rows)
            self.update(uid, **fields)
        return count

    def set_speaker(self, uid, segment_id, name):
        """Say who spoke one line, and leave the others."""
        with self.lock, self.db:
            self.db.execute("UPDATE segments SET speaker=? WHERE id=? AND meeting=?", (name, segment_id, uid))
            self.db.execute("DELETE FROM search WHERE rowid IN (SELECT id FROM segments WHERE id=? AND meeting=?)", (segment_id, uid))
            self.db.execute("INSERT INTO search(rowid,meeting,kind,ref,body) SELECT id,meeting,'segment',id,speaker||' '||text FROM segments WHERE id=? AND meeting=?", (segment_id, uid))
            self.db.execute("UPDATE meetings SET transcript=? WHERE id=?", (render_transcript(self.segments(uid)), uid))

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
        words = lambda part: {w for r in part for w in WORD.findall(r["text"].lower()) if len(w) > 3}
        lost = words(r for r in rows if r not in kept) - words(kept)
        row = self.get(uid)
        notes = without(row["notes"] or "", start, end, lost)
        # A title the model made may tell it as well. Without one the meeting gets a new title with its next notes.
        title = "" if row["auto_title"] and lost & set(WORD.findall(row["title"].lower())) else row["title"]
        with self.lock, self.db:
            self.db.execute("INSERT INTO quiet VALUES (?,?,?)", (uid, start, end))
            self.db.execute("DELETE FROM tasks WHERE meeting=? AND at>=? AND at<?", (uid, int(start), end))
            self._write_segments(uid, kept)
            self._forget_answers(uid)
            self.db.execute("UPDATE meetings SET stale=(notes<>''), notes=?, notes_before='', title=? WHERE id=?", (notes, title, uid))
            self._index(uid)
            self._tidy()
        self._forget_in_backups(uid)
        return len(rows) - len(kept)

    # Tasks, questions, people --------------------------------------------------

    def set_tasks(self, uid, tasks):
        with self.lock, self.db:
            self.db.execute("DELETE FROM tasks WHERE meeting=?", (uid,))
            self.db.executemany("INSERT INTO tasks(meeting,text,owner,due,at,done) VALUES (?,?,?,?,?,?)",
                                [(uid, t["text"], t.get("owner", ""), t.get("due", ""), t.get("at"), int(t.get("done", False))) for t in tasks])

    def tasks(self, uid=None, open_only=False):
        sql = "SELECT t.*, m.title, m.created FROM tasks t JOIN meetings m ON m.id=t.meeting WHERE m.binned=''"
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

    # Voices the user chose to remember --------------------------------------------

    def known_voices(self):
        """{name: print}. A print is a row of numbers, not sound."""
        with self.lock:
            return {r["name"]: list(array("f", r["print"])) for r in self.db.execute("SELECT name, print FROM known_voices ORDER BY name COLLATE NOCASE")}

    def know_voice(self, name, print_):
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO known_voices VALUES (?,?)", (name, array("f", print_).tobytes()))

    def forget_voice(self, name):
        with self.lock, self.db:
            self.db.execute("DELETE FROM known_voices WHERE name=?", (name,))

    # Retrieval -----------------------------------------------------------------

    def matching_segments(self, terms, uid=None, folder=None, limit=24):
        """Best transcript lines for any of the terms, ranked by BM25."""
        if not terms:
            return []
        sql = """SELECT s.id, s.meeting, s.start, bm25(search) AS score FROM search JOIN segments s ON s.id=search.ref
                 JOIN meetings m ON m.id=s.meeting WHERE search MATCH ? AND kind='segment' AND m.binned=''"""
        args = [" OR ".join(f'"{t}"*' for t in terms)]
        if uid:
            sql += " AND s.meeting=?"
            args.append(uid)
        if folder:
            sql += " AND m.folder=?"
            args.append(folder)
        with self.lock:
            return [dict(r) for r in self.db.execute(sql + " ORDER BY score LIMIT ?", (*args, limit))]
