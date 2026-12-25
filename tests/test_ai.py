import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

from hush import ask, catalog, hardware, net, notes
from hush.library import Library, parse_transcript
from sample import NOTES, TALK


class FakeEngine:
    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def interrupt(self):
        pass

    def tokens(self, model, text):
        return len(text) // 3

    def chat(self, model, messages, schema=None, on_text=None, cancelled=None, limit=0, temperature=0):
        self.seen.append(messages)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        reply = json.dumps(reply) if isinstance(reply, dict) else reply
        if on_text:
            on_text(reply)
        return reply


ANSWER = {"title": "Peluncuran Kebun.", "overview": "Tanggal tetap.", "sections": [{"heading": "Harga", "points": [{"text": "Harga Rp29.000 [01:34]", "at": "01:34"}, {"text": "Mengada-ada", "at": "45:00"}]}],
          "decisions": [{"text": "Tetap 15 Januari", "at": "00:58"}], "actions": [{"text": "Perbarui halaman harga", "owner": "Sari", "due": "besok", "at": "[01:42]"}, {"text": "Uji beban", "owner": "Tidak disebutkan", "due": "", "at": ""}], "questions": []}


class NotesTests(unittest.TestCase):
    rows = parse_transcript(TALK)

    def test_notes_cite_only_real_moments(self):
        data, text, language = notes.write(FakeEngine(ANSWER), "m", self.rows)
        self.assertEqual(language, "id")
        self.assertEqual(data["title"], "Peluncuran Kebun")
        self.assertIn("- Harga Rp29.000 [01:34]", text)
        self.assertIn("- Mengada-ada\n", text)
        self.assertIn("- [ ] Perbarui halaman harga (Sari · besok) [01:42]", text)
        self.assertIn("- [ ] Uji beban\n", text + "\n")

    def test_an_action_belongs_to_whoever_promised_it(self):
        reply = dict(ANSWER, actions=[{"text": "Selesaikan perbaikan", "owner": "", "due": "Jumat", "at": "01:12"}])
        self.assertIn("(Dimas · Jumat) [01:12]", notes.write(FakeEngine(reply), "m", self.rows)[1])

    def test_ticked_tasks_stay_ticked_when_notes_are_written_again(self):
        old = "- [x] Perbarui halaman harga (Sari) [01:42]\n- [ ] Uji beban"
        new = "## Tindak lanjut\n- [ ] Uji beban ulang\n- [ ] Perbarui halaman harganya (Sari) [01:42]"
        self.assertEqual([t["done"] for t in notes.tasks_from(notes.keep_ticks(old, new))], [False, True])

    def test_long_meetings_are_read_in_parts(self):
        long = [dict(r, start=r["start"] + 160 * i, end=r["end"] + 160 * i) for i in range(30) for r in self.rows]
        engine = FakeEngine(ANSWER)
        notes.write(engine, "m", long)
        self.assertGreater(len(engine.seen), 2)
        self.assertTrue(all(len(m[1]["content"]) // 3 < 11500 for m in engine.seen))

    def test_tasks_live_in_the_notes(self):
        tasks = notes.tasks_from(NOTES)
        self.assertEqual((tasks[0]["done"], tasks[0]["owner"], tasks[0]["due"], tasks[0]["at"]), (True, "Dimas", "Jumat", 72))
        self.assertEqual(tasks[3]["owner"], "Sari")
        flipped = notes.tasks_from(notes.check_task(NOTES, 1, True))
        self.assertEqual([t["done"] for t in flipped], [True, True, False, False])

    def test_preview_of_unfinished_json(self):
        self.assertEqual(notes.preview('{"title":"x","overview":"Halo \\"dunia\\"","sections":[{"heading":"A","points":[{"text":"sat'), 'Halo "dunia"\n\n\n## A\n- sat')

    def test_language_guess(self):
        self.assertEqual(notes.guess_language("we have to do this and that is the plan for it"), "en")


class AskTests(unittest.TestCase):
    def setUp(self):
        self.lib = Library(tempfile.mkdtemp())
        self.uid = self.lib.new("Kebun")
        self.lib.set_segments(self.uid, parse_transcript(TALK))
        self.lib.set_segments(self.lib.new("Lain"), parse_transcript("[00:01] A · Cuaca cerah hari ini."))
        self.addCleanup(self.lib.close)

    def test_sources_point_at_the_right_meeting(self):
        text, sources = ask.context(self.lib, "Berapa harga per bulan?")
        self.assertTrue(any(s["meeting"] == self.uid and 55 <= s["start"] <= 80 for s in sources))
        self.assertNotIn("Cuaca", text)

    def test_citations_are_renumbered_and_invented_ones_dropped(self):
        sources = [{"n": n} for n in range(3)]
        text, used = ask.renumber("Ya [3], betul [S1, 3] [9].", sources)
        self.assertEqual(text, "Ya [1], betul [2][1].")
        self.assertEqual([s["n"] for s in used], [2, 0])
        self.assertEqual(ask.renumber("Ya [1][1] [1], betul [1][2].", sources)[0], "Ya [1], betul [1][2].")

    def test_a_citation_to_the_wrong_excerpt_is_moved(self):
        sources = [{"text": "Peluncuran tetap tanggal lima belas Januari"}, {"text": "Uji beban minggu depan"}]
        self.assertEqual(ask.check_citations("Peluncuran tanggal lima belas Januari [2].", sources), "Peluncuran tanggal lima belas Januari [1].")
        self.assertEqual(ask.check_citations("The launch happens in January [2].", [{"text": "Harga"}, {"text": "Peluncuran"}]), "The launch happens in January [2].")

    def test_question_reaches_the_model_with_excerpts(self):
        engine = FakeEngine("Rp29.000 [1, 01:34].")
        reply, sources = ask.answer(engine, "m", self.lib, "Berapa harganya?", self.uid)
        self.assertEqual((reply, len(sources)), ("Rp29.000 [1].", 1))
        self.assertIn("Answer in Indonesian", engine.seen[0][0]["content"])


class DownloadTests(unittest.TestCase):
    def test_resume_verify_and_reject(self):
        body = bytes(range(256)) * 5000
        ranges = []

        class Server(BaseHTTPRequestHandler):
            def do_GET(self):
                start = int((self.headers.get("Range") or "bytes=0-")[6:-1])
                ranges.append(start)
                self.send_response(206 if start else 200)
                self.end_headers()
                self.wfile.write(body[start:])

            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Server)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        folder = Path(tempfile.mkdtemp())
        file = catalog.File("m.bin", f"http://127.0.0.1:{server.server_port}/m", len(body), hashlib.sha256(body).hexdigest())
        (folder / "m.bin.part").write_bytes(body[:1000])
        catalog._fetch(file, folder / "m.bin", lambda n: None, lambda: False)
        self.assertEqual((ranges, (folder / "m.bin").read_bytes() == body), ([1000], True))
        bad = catalog.File("b.bin", file.url, len(body), "0" * 64)
        with self.assertRaisesRegex(ValueError, "checksum"):
            catalog._fetch(bad, folder / "b.bin", lambda n: None, lambda: False)
        self.assertEqual([p.name for p in folder.iterdir()], ["m.bin"])

    def test_every_large_file_is_pinned(self):
        for model in catalog.MODELS.values():
            for file in model.files:
                self.assertTrue(file.url.startswith("https://"))
                self.assertNotIn("/main/", file.url)
                self.assertTrue(file.sha256 or file.size < 5e6, file.name)

    def test_recommendations(self):
        self.assertEqual(hardware.recommend(8, 0), ("qwen3-1.7b", "whisper-small"))
        self.assertEqual(hardware.recommend(16, 0)[0], "gemma-4-e2b")
        self.assertEqual(hardware.recommend(32, 0), ("gemma-4-e4b", "whisper-turbo"))


class NetworkTests(unittest.TestCase):
    def test_ledger_records_the_internet_and_nothing_local(self):
        net.use_ledger(Path(tempfile.mkdtemp()) / "n.jsonl")
        with patch("urllib.request.OpenerDirector.open"):
            net.open_url("https://example.org/x?secret=1", "calendar")
            net.open_url("http://127.0.0.1:1/x", "webhook")
        self.assertEqual([(r["host"], r["purpose"]) for r in net.history()], [("example.org", "calendar")])
        with self.assertRaises(ValueError):
            net.open_url("http://example.org", "calendar")
