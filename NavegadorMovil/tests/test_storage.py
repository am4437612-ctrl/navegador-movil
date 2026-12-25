import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from browser.storage import Database


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "data.db")

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_settings_defaults_and_updates(self):
        self.assertEqual(self.db.get_setting("search_engine"), "google")
        self.assertEqual(self.db.get_setting("homepage"), "start")
        self.db.set_setting("theme", "dark")
        self.assertEqual(self.db.get_setting("theme"), "dark")
        self.assertEqual(self.db.all_settings()["theme"], "dark")
        self.assertEqual(self.db.get_setting("unknown", "x"), "x")

    def test_history(self):
        self.db.add_visit("https://a.com", "A", ts=1000)
        self.db.add_visit("https://b.com", "B", ts=2000)
        self.db.add_visit("https://a.com", "A2", ts=3000)
        rows = self.db.recent_visits()
        self.assertEqual([r["url"] for r in rows], ["https://a.com", "https://b.com", "https://a.com"])
        self.assertEqual(rows[0]["title"], "A2")
        unique = self.db.recent_unique(5)
        self.assertEqual([r["url"] for r in unique], ["https://a.com", "https://b.com"])
        self.assertEqual(unique[0]["visits"], 2)
        top = self.db.top_sites(1)
        self.assertEqual(top[0]["url"], "https://a.com")
        self.assertEqual(len(self.db.recent_visits(query="b.com")), 1)
        self.assertEqual(len(self.db.recent_visits(query="B")), 1)
        self.assertEqual(len(self.db.recent_visits(query="%")), 0)
        self.db.update_visit_title(rows[0]["id"], "Nuevo")
        self.assertEqual(self.db.recent_visits()[0]["title"], "Nuevo")
        self.db.delete_visit(rows[0]["id"])
        self.assertEqual(self.db.history_count(), 2)
        self.db.clear_history()
        self.assertEqual(self.db.history_count(), 0)

    def test_bookmarks(self):
        self.assertFalse(self.db.is_bookmarked("https://a.com"))
        self.db.add_bookmark("https://a.com", "A", ts=1000)
        self.assertTrue(self.db.is_bookmarked("https://a.com"))
        self.db.add_bookmark("https://b.com", "B", ts=2000)
        self.assertEqual([b["url"] for b in self.db.list_bookmarks()], ["https://b.com", "https://a.com"])
        self.assertEqual(len(self.db.list_bookmarks(query="b.com")), 1)
        self.db.update_bookmark_title("https://a.com", "Título nuevo")
        self.assertEqual(self.db.list_bookmarks()[1]["title"], "Título nuevo")
        self.assertTrue(self.db.toggle_bookmark("https://c.com", "C"))
        self.assertFalse(self.db.toggle_bookmark("https://a.com"))
        self.assertFalse(self.db.is_bookmarked("https://a.com"))
        self.assertEqual(self.db.bookmark_count(), 2)

    def test_downloads(self):
        did = self.db.add_download("file.zip", "/tmp/file.zip", "https://a.com/file.zip", 100, 10, "progress", ts=1000)
        self.assertEqual(self.db.list_downloads()[0]["filename"], "file.zip")
        self.db.update_download(did, received_bytes=100, state="completed", invalid_field="x")
        row = self.db.list_downloads()[0]
        self.assertEqual(row["state"], "completed")
        self.assertEqual(row["received_bytes"], 100)
        self.db.add_download("b.bin", "/tmp/b.bin", "", 5, 1, "paused", ts=2000)
        self.db.mark_unfinished_downloads_interrupted()
        states = {r["filename"]: r["state"] for r in self.db.list_downloads()}
        self.assertEqual(states, {"file.zip": "completed", "b.bin": "interrupted"})
        self.db.delete_download(did)
        self.assertEqual(len(self.db.list_downloads()), 1)

    def test_comments(self):
        self.assertEqual(self.db.comment_count(), 0)
        self.assertEqual(self.db.list_comments(), [])
        c1 = self.db.add_comment("Sugerencia", "  Añadir lector  ", "yo@example.com", ts=1000)
        c2 = self.db.add_comment("Error", "Fallo al abrir", "", ts=2000)
        c3 = self.db.add_comment("", "Sin tipo", ts=3000)
        rows = self.db.list_comments()
        self.assertEqual([r["id"] for r in rows], [c3, c2, c1])
        self.assertEqual(rows[2]["message"], "Añadir lector")
        self.assertEqual(rows[2]["kind"], "Sugerencia")
        self.assertEqual(rows[2]["contact"], "yo@example.com")
        self.assertEqual(rows[2]["sent"], 0)
        self.assertEqual(rows[1]["kind"], "Error")
        self.assertEqual(rows[0]["contact"], "")
        self.assertEqual(len(self.db.list_comments(limit=1)), 1)
        self.assertEqual(self.db.comment_count(), 3)
        self.db.mark_comment_sent(c1)
        self.assertEqual(self.db.get_comment(c1)["sent"], 1)
        self.assertEqual(self.db.get_comment(c2)["sent"], 0)
        self.assertIsNone(self.db.get_comment(9999))
        self.db.delete_comment(c2)
        self.assertEqual(self.db.comment_count(), 2)
        self.assertIsNone(self.db.get_comment(c2))
        self.db.clear_comments()
        self.assertEqual(self.db.comment_count(), 0)
        self.assertEqual(self.db.list_comments(), [])


if __name__ == "__main__":
    unittest.main()
