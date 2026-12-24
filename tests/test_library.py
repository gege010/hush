from pathlib import Path
import sqlite3
import tempfile
import unittest

from hush import export
from hush.library import Library, clock, parse_transcript, seconds
from sample import NOTES, TALK


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())

    def test_version_1_library_is_upgraded_and_backed_up(self):
        db = sqlite3.connect(self.root / "library.sqlite3")
        db.execute("CREATE TABLE meetings (id TEXT PRIMARY KEY, title TEXT, platform TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, transcript TEXT DEFAULT '', notes TEXT DEFAULT '')")
        db.execute("CREATE TABLE questions (meeting TEXT NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL)")
        db.execute("INSERT INTO meetings(id,title,platform,transcript,notes) VALUES ('a','Lama','Zoom','[00:01] Pembicara 1 · Setuju.\n[01:02:03] Tanpa nama','Keputusan')")
        db.execute("INSERT INTO questions VALUES ('a','Apa?','Itu.')")
        db.commit()
        db.close()
        lib = Library(self.root)
        rows = lib.segments("a")
        self.assertEqual([(r["start"], r["speaker"], r["text"]) for r in rows], [(1, "Pembicara 1", "Setuju."), (3723, "", "Tanpa nama")])
        self.assertEqual(lib.get("a")["notes"], "Keputusan")
        self.assertEqual(lib.questions("a")[0]["answer"], "Itu.")
        self.assertEqual(len(lib.list("setuju")), 1)
        self.assertTrue((self.root / "library.v1-backup.sqlite3").exists())
        lib.close()
        Library(self.root).close()          # opening again changes nothing

    def test_search_folders_and_delete(self):
        lib = Library(self.root)
        uid = lib.new("Tinjauan", "Zoom")
        lib.set_segments(uid, parse_transcript(TALK))
        lib.new("Lain")
        for query in ("tinjauan", "sinkron", "zoom", "promosi dijadwalkan" if False else "materi promosi"):
            self.assertEqual([m["id"] for m in lib.list(query)], [uid], query)
        self.assertEqual(lib.list('"(* AND'), [])
        lib.update(uid, folder="Kebun")
        self.assertEqual(lib.folders(), ["Kebun"])
        self.assertEqual(len(lib.list(folder="Kebun")), 1)
        lib.delete(uid)
        self.assertFalse(lib.folder(uid).exists())
        self.assertEqual(lib.list("sinkron"), [])
        lib.close()

    def test_hushed_words_leave_no_trace(self):
        lib = Library(self.root)
        uid, other = lib.new("Gaji"), lib.new("Lain")
        lib.set_segments(uid, parse_transcript("[00:01] A · Halo semuanya\n[00:10] A · Gajinya kodezebra juta\n[00:20] A · Kita lanjut besok"))
        lib.update(uid, notes="Rapat singkat. Gajinya kodezebra juta.\n\n## Gaji\n- Naik jadi kodezebra [00:10]\n\n## Lain\n- Lanjut besok [00:20]\n- [ ] Transfer kodezebra (A) [00:10]", notes_before="kodezebra")
        lib.remember("*", "Berapa?", "kodezebra [1]", '[{"meeting":"%s"}]' % uid)
        lib.remember("*", "Lain?", "tetap ada", '[{"meeting":"%s"}]' % other)
        backup = sqlite3.connect(self.root / "library.v1-backup.sqlite3")
        with backup:
            backup.execute("CREATE TABLE meetings (id TEXT, transcript TEXT)")
            backup.execute("INSERT INTO meetings VALUES (?, 'kodezebra'), ('lama', 'tetap')", (uid,))
        backup.close()
        lib.hush(uid, 9, 15)
        self.assertEqual(lib.get(uid)["notes"], "Rapat singkat.\n\n## Lain\n- Lanjut besok [00:20]")
        self.assertEqual([q["answer"] for q in lib.questions("*")], ["tetap ada"])
        lib.close()
        for path in self.root.glob("*.sqlite3*"):
            self.assertNotIn(b"zebra", path.read_bytes(), path.name)

    def test_version_2_library_is_upgraded(self):
        lib = Library(self.root)
        uid = lib.new("Lama")
        with lib.db:
            lib.db.execute("DROP TABLE known_voices")
            lib.db.execute("ALTER TABLE meetings DROP COLUMN notes_before")
            lib.db.execute("ALTER TABLE meetings DROP COLUMN number")
            lib.db.execute("PRAGMA user_version=2")
        lib.close()
        lib = Library(self.root)
        lib.know_voice("Rani", [0.5, -0.25])
        self.assertEqual((lib.get(uid)["title"], lib.get(uid)["notes_before"], lib.known_voices()), ("Lama", "", {"Rani": [0.5, -0.25]}))
        self.assertTrue((self.root / "library.v2-backup.sqlite3").exists())
        self.assertEqual(len(lib.list("lama")), 1)
        lib.close()

    def test_a_misheard_word_is_corrected_everywhere(self):
        lib = Library(self.root)
        uid = lib.new("Rapat husy")
        lib.set_segments(uid, parse_transcript("[00:01] A · Husy bagus, husyan tidak\n[00:05] A · Pakai husy"))
        lib.update(uid, notes="- husy siap [00:01]")
        self.assertEqual(lib.replace(uid, "husy", "Hush"), 4)
        self.assertEqual([r["text"] for r in lib.segments(uid)], ["Hush bagus, husyan tidak", "Pakai Hush"])
        self.assertEqual((lib.get(uid)["title"], lib.get(uid)["notes"], len(lib.list("hush"))), ("Rapat Hush", "- Hush siap [00:01]", 1))
        lib.close()

    def test_hushed_words_are_gone_everywhere(self):
        lib = Library(self.root)
        uid = lib.new("Rahasia")
        lib.set_segments(uid, parse_transcript(TALK))
        lib.update(uid, notes=NOTES)
        lib.set_tasks(uid, [{"text": "Selesaikan perbaikan", "at": 72}])
        self.assertEqual(lib.hush(uid, 72, 80), 1)
        self.assertNotIn("Setuju", lib.get(uid)["transcript"])
        self.assertEqual(lib.list("setuju"), [])
        self.assertEqual(lib.tasks(uid), [])
        self.assertEqual(lib.get(uid)["stale"], 1)
        self.assertEqual(lib.quiet(uid), [{"start": 72, "end": 80}])
        lib.close()

    def test_rename_and_edit(self):
        lib = Library(self.root)
        uid = lib.new("Nama")
        lib.set_segments(uid, parse_transcript(TALK))
        lib.rename_speaker(uid, "Rani", "Rani Putri")
        self.assertIn("Rani Putri · Oke", lib.get(uid)["transcript"])
        first = lib.segments(uid)[0]
        lib.edit_segment(uid, first["id"], "Diperbaiki")
        self.assertEqual(lib.segments(uid)[0]["text"], "Diperbaiki")
        lib.close()

    def test_clock(self):
        for value in (0, 59, 61, 3723):
            self.assertEqual(seconds(clock(value)), value)


class ExportTests(unittest.TestCase):
    words = {"my_notes": "Catatan saya", "transcript": "Transkrip"}
    meeting = {"title": "Kebun", "notes": NOTES, "jottings": "Tanya harga"}

    def test_word_pdf_markdown_and_subtitles(self):
        from docx import Document
        from PySide6.QtGui import QGuiApplication
        app = QGuiApplication.instance() or QGuiApplication([])
        folder, segments = Path(tempfile.mkdtemp()), parse_transcript(TALK)
        export.docx(folder / "a.docx", self.meeting, segments, self.words)
        text = "\n".join(p.text for p in Document(folder / "a.docx").paragraphs)
        self.assertIn("☑ Selesaikan perbaikan", text)
        self.assertIn("Rani  Oke", text)
        export.pdf(folder / "a.pdf", self.meeting, segments, self.words)
        self.assertEqual((folder / "a.pdf").read_bytes()[:4], b"%PDF")
        self.assertIn("## Transkrip", export.markdown(self.meeting, segments, self.words))
        back = export.read_subtitles(export.srt(segments))
        self.assertEqual([(r["start"], r["speaker"], r["text"]) for r in back], [(r["start"], r["speaker"], r["text"]) for r in segments])

    def test_notes_cannot_inject_markup(self):
        self.assertEqual(export.inline("<img src=x> **a** [00:15]", "at:", "red"),
                         '&lt;img src=x&gt; <b>a</b> <a href="at:15" style="color:red;text-decoration:none">00:15</a>')

    def test_vtt_voices(self):
        rows = export.read_subtitles("WEBVTT\n\n1\n00:01.500 --> 00:03.000\n<v Ayu>Halo</v>\n")
        self.assertEqual((rows[0]["speaker"], rows[0]["text"], rows[0]["start"]), ("Ayu", "Halo", 1.5))

    def test_web_page_is_self_contained_and_escaped(self):
        path = Path(tempfile.mkdtemp()) / "a.html"
        export.page(path, self.meeting | {"title": "<script>x</script>"}, parse_transcript(TALK), self.words)
        text = path.read_text(encoding="utf-8")
        self.assertNotIn("<script", text)
        self.assertNotRegex(text, r"(src|href)=")
        self.assertEqual(text.count("<ul>"), text.count("</ul>"))
        self.assertIn("Transkrip", text)
