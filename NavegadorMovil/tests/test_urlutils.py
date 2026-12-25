import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from browser import urlutils as u


class NormalizeInputTests(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(u.normalize_input(""))
        self.assertIsNone(u.normalize_input("   "))

    def test_search_phrase(self):
        url = u.normalize_input("clima en madrid")
        self.assertEqual(url, "https://www.google.com/search?q=clima+en+madrid")

    def test_single_word_is_search(self):
        self.assertEqual(u.normalize_input("python"), "https://www.google.com/search?q=python")

    def test_other_engine(self):
        url = u.normalize_input("recetas", "duckduckgo")
        self.assertEqual(url, "https://duckduckgo.com/?q=recetas")

    def test_full_urls_preserved(self):
        for url in ("https://example.com", "http://example.com/a?b=1#c", "https://example.com:8080/x"):
            self.assertEqual(u.normalize_input(url), url)

    def test_domains_get_https(self):
        self.assertEqual(u.normalize_input("example.com"), "https://example.com")
        self.assertEqual(u.normalize_input("www.example.com/path?x=1"), "https://www.example.com/path?x=1")
        self.assertEqual(u.normalize_input("sub.domain.co.uk"), "https://sub.domain.co.uk")
        self.assertEqual(u.normalize_input("ejemplo.es"), "https://ejemplo.es")

    def test_local_hosts_get_http(self):
        self.assertEqual(u.normalize_input("localhost"), "http://localhost")
        self.assertEqual(u.normalize_input("localhost:8000"), "http://localhost:8000")
        self.assertEqual(u.normalize_input("localhost:3000/app"), "http://localhost:3000/app")
        self.assertEqual(u.normalize_input("127.0.0.1:8080/x"), "http://127.0.0.1:8080/x")
        self.assertEqual(u.normalize_input("192.168.1.10"), "http://192.168.1.10")
        self.assertEqual(u.normalize_input("[::1]:8000"), "http://[::1]:8000")

    def test_not_urls_become_search(self):
        for text in ("2+2", "hola.", "version 1.2", "foo/bar", "user@example.com", "javascript:alert(1)", "mailto:a@b.com"):
            with self.subTest(text=text):
                self.assertIn("/search?q=", u.normalize_input(text))

    def test_scheme_validation(self):
        self.assertIn("/search?q=", u.normalize_input("http://"))
        self.assertEqual(u.normalize_input("about:blank"), "about:blank")
        self.assertIn("/search?q=", u.normalize_input("about:config"))
        self.assertEqual(u.normalize_input("file:///C:/x/index.html"), "file:///C:/x/index.html")

    def test_invalid_ips_and_ports(self):
        for text in ("999.1.1.1", "example.com:99999", "example.com:abc", "example..com", "-example.com", "example.123"):
            with self.subTest(text=text):
                self.assertIn("/search?q=", u.normalize_input(text))

    def test_unicode_domain(self):
        self.assertEqual(u.normalize_input("español.es"), "https://español.es")

    def test_protocol_relative(self):
        self.assertEqual(u.normalize_input("//example.com/x"), "https://example.com/x")


class UrlOnlyTests(unittest.TestCase):
    def test_url_only(self):
        self.assertEqual(u.normalize_url_only("example.com"), "https://example.com")
        self.assertEqual(u.normalize_url_only("localhost:3000"), "http://localhost:3000")
        self.assertEqual(u.normalize_url_only("https://a.b/c"), "https://a.b/c")
        self.assertIsNone(u.normalize_url_only("hola mundo"))
        self.assertIsNone(u.normalize_url_only("python"))
        self.assertIsNone(u.normalize_url_only("javascript:alert(1)"))

    def test_parse_homepage(self):
        self.assertEqual(u.parse_homepage(""), "start")
        self.assertEqual(u.parse_homepage("inicio"), "start")
        self.assertEqual(u.parse_homepage("Página de inicio"), "start")
        self.assertEqual(u.parse_homepage("example.com"), "https://example.com")
        self.assertIsNone(u.parse_homepage("no es una url"))
        self.assertEqual(u.homepage_url("start"), None)
        self.assertEqual(u.homepage_url("https://example.com"), "https://example.com")


class DisplayTests(unittest.TestCase):
    def test_pretty_url(self):
        self.assertEqual(u.pretty_url("https://www.example.com/"), "example.com")
        self.assertEqual(u.pretty_url("https://www.example.com/a/b/"), "example.com/a/b")
        self.assertEqual(u.pretty_url("https://example.com:8080/a?x=1#f"), "example.com:8080/a?x=1#f")
        self.assertEqual(u.pretty_url("http://localhost:3000/"), "localhost:3000")
        self.assertEqual(u.pretty_url("file:///C:/Users/x/index.html"), "C:/Users/x/index.html")
        self.assertEqual(u.pretty_url(""), "")

    def test_host_of(self):
        self.assertEqual(u.host_of("https://www.google.com/search?q=a"), "google.com")
        self.assertEqual(u.host_of("http://localhost:3000/x"), "localhost:3000")
        self.assertEqual(u.host_of("https://example.com:443/"), "example.com")
        self.assertEqual(u.host_of("file:///C:/x"), "Archivo local")

    def test_classification(self):
        self.assertTrue(u.is_web_url("https://example.com"))
        self.assertTrue(u.is_web_url("file:///C:/a.html"))
        self.assertFalse(u.is_web_url("about:blank"))
        self.assertTrue(u.is_recordable_url("https://example.com"))
        self.assertFalse(u.is_recordable_url("file:///C:/a.html"))
        self.assertFalse(u.is_recordable_url("localhost"))

    def test_bytes(self):
        self.assertEqual(u.format_bytes(0), "0 B")
        self.assertEqual(u.format_bytes(1536), "1,5 KB")
        self.assertEqual(u.format_bytes(5 * 1024 * 1024), "5,0 MB")
        self.assertEqual(u.format_bytes(None), "—")

    def test_dates(self):
        now = time.mktime((2026, 12, 25, 12, 0, 0, 0, 0, -1))
        today = now - 3600
        yesterday = now - 86400
        older = time.mktime((2026, 12, 20, 12, 0, 0, 0, 0, -1))
        self.assertEqual(u.date_heading(today, now), "Hoy")
        self.assertEqual(u.date_heading(yesterday, now), "Ayer")
        self.assertEqual(u.date_heading(older, now), "Domingo, 20 de diciembre")
        self.assertEqual(u.friendly_time(yesterday, now), "Ayer")


if __name__ == "__main__":
    unittest.main()
