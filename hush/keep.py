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

from . import export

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
            ids = [r[0] for r in source.execute("SELECT id FROM meetings WHERE state<>'recording'")]
        finally:
            source.close()
        files = [p for uid in ids for p in sorted((database.parent / uid).glob("*")) if p.is_file()]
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
                    report(done / total)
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
                    for info, name in sizes.get(row["id"], []):
                        with box.open(info) as packed, open(folder / name, "wb") as out:
                            shutil.copyfileobj(packed, out, 1 << 20)
                    _adopt(library, old, row)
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
    row = row | {"copy": "", "state": "ready" if row["state"] != "failed" else "failed"}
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
    """True when Hush wrote this file for this meeting. Any other file is left alone."""
    try:
        with open(path, encoding="utf-8") as handle:
            return any(line.strip() == MARK + uid for line in handle.read(3000).split("---")[1].splitlines())
    except (OSError, UnicodeDecodeError, IndexError):
        return False


def write_copy(folder, meeting, segments, people, words):
    """Write the meeting as one Markdown file with its details on top. Returns the path."""
    folder, uid = Path(folder), meeting["id"]
    folder.mkdir(parents=True, exist_ok=True)
    moment = datetime.fromisoformat(meeting["created"]).replace(tzinfo=timezone.utc).astimezone()
    title = " ".join(re.sub(r'[\\/:*?"<>|#^\[\]\x00-\x1f]', " ", meeting["title"] or "Hush").split()).strip(". ")[:90] or "Hush"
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
    part = path.with_suffix(".part")
    part.write_text("\n".join(about) + export.markdown(meeting, segments, words), encoding="utf-8", newline="\n")
    os.replace(part, path)
    if meeting["copy"] and Path(meeting["copy"]) != path:
        drop_copy(meeting)
    return str(path)


def drop_copy(meeting):
    if meeting.get("copy") and _mine(meeting["copy"], meeting["id"]):
        Path(meeting["copy"]).unlink(missing_ok=True)
