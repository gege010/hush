"""Copies that belong to the user: one backup file, and a folder of Markdown files for other note apps."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
import zipfile
import zlib

from . import export
from .audio import GONE

DATABASE = "library.sqlite3"
MARK = "hush: "


# One file with everything ------------------------------------------------------

def backup(database, target, report=lambda fraction: None, cancelled=lambda: False):
    """Every meeting with its sound in one zip. The file appears only when it is complete."""
    database, target = Path(database), Path(target)
    part = target.with_name(target.name + ".part")
    with tempfile.TemporaryDirectory(dir=database.parent, prefix=".backup-") as room:
        copy = Path(room) / DATABASE
        source = sqlite3.connect(database)
        try:
            source.execute("VACUUM INTO ?", (str(copy),))
            ids = [r[0] for r in source.execute("SELECT id FROM meetings")]
        finally:
            source.close()
        kept = lambda p: p.is_file() and not p.name.startswith(".") and (p.suffix == ".json" or not (p.parent / GONE).exists())
        files = [p for uid in ids for p in sorted((database.parent / uid).glob("*")) if kept(p)]
        total, done = sum(p.stat().st_size for p in files) or 1, 0
        if shutil.disk_usage(target.parent).free < total + copy.stat().st_size:
            raise ValueError("disk")
        try:
            with zipfile.ZipFile(part, "w", zipfile.ZIP_STORED, allowZip64=True) as out:
                out.write(copy, DATABASE, zipfile.ZIP_DEFLATED)
                for path in files:
                    if cancelled():
                        raise InterruptedError
                    size = path.stat().st_size
                    out.write(path, f"{path.parent.name}/{path.name}", zipfile.ZIP_DEFLATED, 1)
                    done += size
                    report(min(1.0, done / total))
            os.replace(part, target)
        finally:
            part.unlink(missing_ok=True)


def restore(library, source, report=lambda fraction: None):
    """Add the meetings of a backup that are not here yet. What is here already stays as it is. Returns how many came back."""
    from .library import SCHEMA, Library
    with tempfile.TemporaryDirectory(dir=library.root, prefix=".backup-", ignore_cleanup_errors=True) as room:
        try:
            box = zipfile.ZipFile(source)
            with box, box.open(DATABASE) as packed, open(Path(room) / DATABASE, "wb") as out:
                shutil.copyfileobj(packed, out)
            check = sqlite3.connect(Path(room) / DATABASE)
            try:
                newer = check.execute("PRAGMA user_version").fetchone()[0] > SCHEMA
                check.execute("SELECT id FROM meetings LIMIT 1")
            finally:
                check.close()
        except (zipfile.BadZipFile, KeyError, sqlite3.DatabaseError, OSError):
            raise ValueError("bad_backup") from None
        if newer:
            raise ValueError("newer_backup")
        old = Library(room)          # brings an older layout up to date
        try:
            here = {r[0] for r in library.db.execute("SELECT id FROM meetings")}
            rows = [dict(r) for r in old.db.execute("SELECT * FROM meetings ORDER BY number") if r["id"] not in here and re.fullmatch(r"[\w-]{1,64}", r["id"])]
            with zipfile.ZipFile(source) as box:
                sizes = {}
                for info in box.infolist():
                    uid, _, name = info.filename.partition("/")
                    if re.fullmatch(r"[\w][\w .()-]{0,120}", name):          # a plain file name, never a path
                        sizes.setdefault(uid, []).append((info, name))
                need = sum(info.file_size for row in rows for info, _ in sizes.get(row["id"], []))
                if shutil.disk_usage(library.root).free < need * 1.05:
                    raise ValueError("disk")
                for index, row in enumerate(rows):
                    folder = library.folder(row["id"])
                    folder.mkdir(exist_ok=True)
                    try:
                        for info, name in sizes.get(row["id"], []):
                            with box.open(info) as packed, open(folder / name, "wb") as out:
                                shutil.copyfileobj(packed, out, 1 << 20)
                        _adopt(library, old, row)
                    except (zipfile.BadZipFile, zlib.error, EOFError):          # a damaged file: what came before it stays
                        shutil.rmtree(folder, ignore_errors=True)
                        raise ValueError("bad_backup") from None
                    except BaseException:
                        shutil.rmtree(folder, ignore_errors=True)
                        raise
                    report((index + 1) / len(rows))
            known = library.known_voices()
            for name, print_ in old.known_voices().items():
                if name not in known:
                    library.know_voice(name, print_)
        finally:
            old.close()
    return len(rows)


def _adopt(library, old, row):
    uid = row["id"]
    # What was still being recorded or transcribed when the backup was made is picked up again.
    row = row | {"copy": "", "state": {"recording": "waiting", "transcribing": "waiting"}.get(row["state"], row["state"])}
    with library.lock, library.db:
        row["number"] = library.db.execute("SELECT coalesce(max(number),0)+1 FROM meetings").fetchone()[0]
        library.db.execute(f"INSERT INTO meetings({','.join(row)}) VALUES ({','.join('?' * len(row))})", tuple(row.values()))
        for table, names in (("quiet", "meeting,start,end"), ("roster", "meeting,name"), ("questions", "meeting,question,answer,sources"), ("tasks", "meeting,text,owner,due,at,done")):
            found = [tuple(r) for r in old.db.execute(f"SELECT {names} FROM {table} WHERE meeting=?", (uid,))]
            library.db.executemany(f"INSERT INTO {table}({names}) VALUES ({','.join('?' * (names.count(',') + 1))})", found)
        library._write_segments(uid, old.segments(uid))
        library._index(uid)


# A folder of Markdown files ------------------------------------------------------

def _mine(path, uid):
    """True when Hush wrote this file for this meeting. Any other file is left alone. OSError when it cannot be read now."""
    try:
        with open(path, encoding="utf-8") as handle:
            if handle.readline().strip() != "---":
                return False
            for line in handle:
                if line.strip() in ("---", MARK + uid):
                    return line.strip() != "---"
    except (FileNotFoundError, NotADirectoryError, UnicodeDecodeError):
        pass
    return False


def away(path):
    """The drive or folder this file is on is not there now, so nothing can be said about the file."""
    path = Path(path)
    return not path.exists() and not Path(path.anchor).exists()


def write_copy(folder, meeting, segments, people, words):
    """Write the meeting as one Markdown file with its details on top. Returns the path."""
    folder, uid = Path(folder), meeting["id"]
    folder.mkdir(parents=True, exist_ok=True)
    moment = datetime.fromisoformat(meeting["created"]).replace(tzinfo=timezone.utc).astimezone()
    title = " ".join(re.sub(r'[\\/:*?"<>|#^\[\]\x00-\x1f]', " ", meeting["title"] or "Hush").split()).strip(". ")
    title = title.encode()[:150].decode(errors="ignore").strip(". ") or "Hush"          # file systems count bytes
    path, count = folder / f"{moment:%Y-%m-%d} {title}.md", 1
    while path.exists() and not _mine(path, uid):
        count += 1
        path = folder / f"{moment:%Y-%m-%d} {title} {count}.md"
    quote = lambda text: json.dumps(text, ensure_ascii=False)
    about = ["---", f"title: {quote(meeting['title'])}", f"date: {moment:%Y-%m-%dT%H:%M}", f"minutes: {round(meeting['duration'] / 60)}"]
    about += [f"platform: {quote(meeting['platform'])}"] if meeting["platform"] else []
    about += [f"folder: {quote(meeting['folder'])}"] if meeting["folder"] else []
    about += ["people:", *(f"  - {quote(name)}" for name in people)] if people else []
    about += [MARK + uid, f"link: hush://meeting/{uid}", "---", ""]
    part = folder / f".{uid}.part"
    try:
        part.write_text("\n".join(about) + export.markdown(meeting, segments, words), encoding="utf-8", newline="\n")
        os.replace(part, path)
    finally:
        part.unlink(missing_ok=True)
    return str(path)


def drop_copy(path, uid):
    """Take back a file Hush wrote. OSError when that is not possible now."""
    if path and away(path):
        raise OSError("drive is away")
    if path and _mine(path, uid):
        Path(path).unlink(missing_ok=True)
