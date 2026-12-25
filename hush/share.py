"""Ways for the user's own tools to reach the library: a signed webhook, a command line and an MCP server."""
import argparse
import hashlib
import hmac
import json
from pathlib import Path
import sqlite3
import sys
import time
from uuid import uuid4

from . import net, paths


def notify(url, secret, uid):
    """Tell another program that notes are ready. Only the meeting id is sent, never its content."""
    if not secret:
        raise ValueError("webhook_secret")
    stamp = str(int(time.time()))
    body = json.dumps({"event": "notes.ready", "event_id": uuid4().hex, "meeting_id": uid}).encode()
    signature = hmac.new(secret.encode(), stamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    with net.open_url(url, "webhook", body, {"Content-Type": "application/json", "X-Hush-Timestamp": stamp, "X-Hush-Signature": signature}, 10) as response:
        return response.status


def read(db_path, query="", uid=None):
    connection = sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        if uid:
            row = connection.execute("SELECT id,title,platform,created,folder,transcript,notes,jottings FROM meetings WHERE id=? AND binned=''", (uid,)).fetchone()
            return dict(row) | {"link": f"hush://meeting/{uid}"} if row else {}
        return [dict(r) for r in connection.execute("""SELECT id,title,platform,created,folder FROM meetings
            WHERE binned='' AND instr(lower(title||' '||transcript||' '||notes),lower(?))>0 ORDER BY created DESC LIMIT 100""", (query,))]
    finally:
        connection.close()


def tasks(db_path):
    connection = sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in connection.execute("""SELECT t.text,t.owner,t.due,m.title AS meeting,m.id AS meeting_id FROM tasks t
            JOIN meetings m ON m.id=t.meeting WHERE t.done=0 AND m.binned='' ORDER BY m.created DESC""")]
    finally:
        connection.close()


def change(db, uid, **fields):
    """The few things an assistant may change, and only when the user allowed it: title, folder, own notes."""
    from .library import Library
    library = Library(Path(db).parent)
    try:
        row = library.get(uid)
        if not row or row["binned"]:
            raise ValueError("no such meeting")
        if "note" in fields:
            fields = {"jottings": "\n".join(filter(None, (row["jottings"].rstrip(), str(fields["note"]).strip()[:4000])))}
        fields = {key: str(value).strip()[:4000] for key, value in fields.items()}
        if fields.get("title") == "" or fields.get("folder", "").startswith("::"):
            raise ValueError("not allowed")
        library.update(uid, **fields, **({"auto_title": 0} if "title" in fields else {}))
        with open(library.root / "copies.due", "a", encoding="utf-8") as due:          # Hush brings the Markdown copy up to date
            due.write(uid + "\n")
        return {"ok": True}
    finally:
        library.close()


def serve(db, changes=False):
    """A small MCP server over stdio, read-only unless changes is on. No extra packages needed."""
    text = {"type": "string"}
    tools = {
        "search_meetings": ("Search meeting titles, notes and transcripts.", {"query": text}, [], lambda a: read(db, a.get("query", ""))),
        "get_meeting": ("Read one meeting with its notes and transcript.", {"meeting_id": text}, ["meeting_id"], lambda a: read(db, uid=a["meeting_id"])),
        "open_tasks": ("List action items that are not done yet.", {}, [], lambda a: tasks(db)),
    }
    if changes:
        one = lambda field: ({"meeting_id": text, field: text}, ["meeting_id", field])
        tools |= {
            "rename_meeting": ("Give a meeting a new title.", *one("title"), lambda a: change(db, a["meeting_id"], title=a["title"])),
            "file_meeting": ("Put a meeting in a folder. An empty folder takes it out.", *one("folder"), lambda a: change(db, a["meeting_id"], folder=a["folder"])),
            "add_note": ("Add a line to the user's own notes for a meeting.", *one("note"), lambda a: change(db, a["meeting_id"], note=a["note"])),
        }
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if "id" not in message:
            continue
        method, params, error, result = message.get("method"), message.get("params") or {}, None, {}
        if method == "initialize":
            result = {"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                      "serverInfo": {"name": "hush", "version": "2"}}
        elif method == "tools/list":
            result = {"tools": [{"name": n, "description": d, "inputSchema": {"type": "object", "properties": p, "required": r}} for n, (d, p, r, _) in tools.items()]}
        elif method == "tools/call" and params.get("name") in tools:
            try:
                value = tools[params["name"]][3](params.get("arguments") or {})
                result = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}]}
            except Exception as exc:
                result = {"content": [{"type": "text", "text": f"{type(exc).__name__}"}], "isError": True}
        elif method != "ping":
            error = {"code": -32601, "message": "Method not found"}
        print(json.dumps({"jsonrpc": "2.0", "id": message["id"], **({"error": error} if error else {"result": result})}, ensure_ascii=False), flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hush.share", description="Read the Hush library from other tools")
    parser.add_argument("--db", type=Path, default=paths.library_dir() / "library.sqlite3")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("search").add_argument("query", nargs="?", default="")
    sub.add_parser("get").add_argument("id")
    sub.add_parser("tasks")
    sub.add_parser("backup", help="write everything to one file").add_argument("file", type=Path)
    sub.add_parser("mcp").add_argument("--allow-changes", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "mcp":
        return serve(args.db, args.allow_changes)
    if args.command == "backup":
        from .keep import backup
        return backup(args.db, args.file)
    value = tasks(args.db) if args.command == "tasks" else read(args.db, getattr(args, "query", ""), getattr(args, "id", None))
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
