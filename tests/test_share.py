from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from hush import detect, meetings, net, share
from hush.library import Library, parse_transcript
from hush.roster import RosterBridge, meeting_room


class ShareTests(unittest.TestCase):
    def test_mcp_server_reads_the_library(self):
        lib = Library(tempfile.mkdtemp())
        uid = lib.new("Peluncuran")
        lib.set_segments(uid, parse_transcript("[00:01] Ayu · Setuju."))
        lib.set_tasks(uid, [{"text": "Kirim draf"}])
        calls = [{"id": 1, "method": "initialize", "params": {}}, {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"},
                 {"id": 3, "method": "tools/call", "params": {"name": "search_meetings", "arguments": {"query": "setuju"}}},
                 {"id": 4, "method": "tools/call", "params": {"name": "get_meeting", "arguments": {"meeting_id": uid}}},
                 {"id": 5, "method": "tools/call", "params": {"name": "open_tasks"}}]
        out = subprocess.run([sys.executable, "-m", "hush.share", "--db", str(lib.path), "mcp"], input="\n".join(json.dumps({"jsonrpc": "2.0", **c}) for c in calls),
                             capture_output=True, encoding="utf-8", timeout=40, cwd=Path(__file__).parent.parent).stdout
        replies = {r["id"]: r["result"] for r in map(json.loads, out.splitlines())}
        self.assertEqual(len(replies), 5)
        self.assertEqual(len(replies[2]["tools"]), 3)
        self.assertEqual(json.loads(replies[3]["content"][0]["text"])[0]["id"], uid)
        self.assertIn("Ayu · Setuju.", json.loads(replies[4]["content"][0]["text"])["transcript"])
        self.assertEqual(json.loads(replies[5]["content"][0]["text"])[0]["text"], "Kirim draf")
        lib.close()

    def test_changes_need_permission(self):
        lib = Library(tempfile.mkdtemp())
        uid = lib.new("Lama")

        def names(*flags):
            calls = [{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "rename_meeting", "arguments": {"meeting_id": uid, "title": "Baru"}}},
                     {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "add_note", "arguments": {"meeting_id": uid, "note": "Ingat"}}}]
            out = subprocess.run([sys.executable, "-m", "hush.share", "--db", str(lib.path), "mcp", *flags], input="\n".join(map(json.dumps, calls)),
                                 capture_output=True, encoding="utf-8", timeout=40, cwd=Path(__file__).parent.parent).stdout
            return len(json.loads(out.splitlines()[0])["result"]["tools"])
        self.assertEqual((names(), lib.get(uid)["title"]), (3, "Lama"))
        self.assertEqual((names("--allow-changes"), lib.get(uid)["title"], lib.get(uid)["jottings"]), (6, "Baru", "Ingat"))
        self.assertEqual(set((lib.root / "copies.due").read_text().split()), {uid}, "the Markdown copy follows")
        for bad in ({"title": " "}, {"folder": "::bin"}):
            with self.assertRaises(ValueError):
                share.change(lib.path, uid, **bad)
        lib.close()

    def test_a_redirect_is_listed_and_may_not_lead_to_plain_or_local_addresses(self):
        ledger = Path(tempfile.mkdtemp()) / "network.jsonl"
        before = net._ledger
        net.use_ledger(ledger)
        try:
            go = lambda url, local=False: net._Redirects("update", local).redirect_request(Request("https://a.example/x"), None, 302, "", {}, url)
            self.assertEqual(go("https://cdn.example/x").full_url, "https://cdn.example/x")
            for bad in ("http://cdn.example/x", "http://127.0.0.1:80/", "https://localhost/", "file:///c:/x"):
                with self.assertRaises(ValueError, msg=bad):
                    go(bad)
            self.assertEqual([r["host"] for r in net.history()], ["cdn.example"])
        finally:
            net._ledger = before

    def test_webhook_is_signed_and_carries_no_content(self):
        with patch("urllib.request.OpenerDirector.open") as send:
            share.notify("https://example.org/hook", "secret", "abc")
        req = send.call_args.args[0]
        self.assertEqual(set(json.loads(req.data)), {"event", "event_id", "meeting_id"})
        expected = hmac.new(b"secret", req.get_header("X-hush-timestamp").encode() + b"." + req.data, hashlib.sha256).hexdigest()
        self.assertEqual(req.get_header("X-hush-signature"), expected)


class CalendarTests(unittest.TestCase):
    NOW = datetime(2026, 12, 23, 1, tzinfo=timezone.utc)

    def test_repeating_moved_and_cancelled_events(self):
        body = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0",
            "BEGIN:VEVENT", "UID:a", "SUMMARY:Stand-up", "DTSTART:20261201T020000Z", "RRULE:FREQ=DAILY;UNTIL=20261226T235959Z", "EXDATE:20261224T020000Z", "DESCRIPTION:https://us02web.zoom.us/j/123.", "END:VEVENT",
            "BEGIN:VEVENT", "UID:a", "RECURRENCE-ID:20261225T020000Z", "SUMMARY:Stand-up pindah", "DTSTART:20261225T090000Z", "END:VEVENT",
            "BEGIN:VEVENT", "UID:b", "SUMMARY:Batal", "STATUS:CANCELLED", "DTSTART:20261223T030000Z", "END:VEVENT",
            "BEGIN:VEVENT", "UID:c", "SUMMARY:Libur", "DTSTART;VALUE=DATE:20261225", "END:VEVENT", "END:VCALENDAR", ""])
        rows = meetings.events(body.encode(), now=self.NOW)
        found = [(r["title"], datetime.fromisoformat(r["start"]).astimezone(timezone.utc).strftime("%d %H")) for r in rows]
        self.assertEqual(found, [("Stand-up", "23 02"), ("Stand-up pindah", "25 09"), ("Stand-up", "26 02")])
        self.assertEqual((rows[0]["platform"], rows[0]["link"]), ("Zoom", "https://us02web.zoom.us/j/123"))

    def test_invited_people_have_names(self):
        lines = ["BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:a", "SUMMARY:Anggaran", "DTSTART:20261226T020000Z", "ORGANIZER;CN=Rani Putri:mailto:r@example.com",
                 "ATTENDEE;CN=\"Dimas\":mailto:d@example.com", "ATTENDEE;CN=s@example.com:mailto:s@example.com", "ATTENDEE:mailto:x@example.com", "END:VEVENT",
                 "BEGIN:VEVENT", "UID:b", "SUMMARY:Sendiri", "DTSTART:20261226T030000Z", "END:VEVENT", "END:VCALENDAR", ""]
        rows = meetings.events("\r\n".join(lines).encode(), now=datetime(2026, 12, 25, tzinfo=timezone.utc))
        self.assertEqual([r["people"] for r in rows], [["Rani Putri", "Dimas"], []])

    def test_lookalike_links_are_refused(self):
        for link in ("https://zoom.us.example.com/j/1", "http://zoom.us/j/1", "https://a@zoom.us/j/1"):
            with self.assertRaises(ValueError):
                meetings.platform_of(link)


class DetectTests(unittest.TestCase):
    def test_calls(self):
        self.assertEqual(detect.current_call(["Zoom.exe"], []), "Zoom")
        self.assertEqual(detect.current_call(["MSTeams"], []), "Microsoft Teams")
        self.assertEqual(detect.current_call(["chrome.exe"], ["Meet - abc-defg-hij - Google Chrome"]), "Google Meet")
        self.assertEqual(detect.current_call(["chrome.exe"], ["Berita"]), "")
        self.assertEqual(detect.current_call(["python.exe"], ["Zoom"]), "")


class RosterTests(unittest.TestCase):
    def test_only_the_paired_room_is_accepted(self):
        received, url = [], "https://us02web.zoom.us/j/12345678901?pwd=ignored"
        bridge = RosterBridge(meeting_room(url), received.append)
        self.addCleanup(bridge.close)
        port, token = bridge.code.split(".", 1)

        def send(room, credential):
            body = json.dumps({"url": room, "names": ["Ayu", "Ayu", " Rio "]}).encode()
            with urlopen(Request(f"http://127.0.0.1:{port}/participants", body, {"Authorization": "Bearer " + credential}), timeout=3) as response:
                return response.status
        self.assertEqual(send("https://app.zoom.us/wc/12345678901/join", token), 204)
        self.assertEqual(received, [["Ayu", "Rio"]])
        for room, credential, code in ((url, "other", 403), (url.replace("78901", "78902"), token, 409)):
            with self.assertRaises(HTTPError) as error:
                send(room, credential)
            self.assertEqual(error.exception.code, code)
