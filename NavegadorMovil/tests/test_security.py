import json
import unittest

from browser.config import APP_CATALOG, APP_CATEGORIES, DEFAULT_SETTINGS, DEFAULT_SHORTCUTS
from browser.security import (
    PERMISSION_TEXT,
    TRACKER_DOMAINS,
    host_matches,
    is_blocked_host,
    is_ip_literal,
    is_local_host,
    normalize_block_domain,
    parse_blocklist,
    upgrade_https_url,
)


class SecurityLogicTests(unittest.TestCase):
    def test_tracker_domains_match_subdomains_only(self):
        self.assertTrue(host_matches("doubleclick.net", TRACKER_DOMAINS))
        self.assertTrue(host_matches("ad.doubleclick.net", TRACKER_DOMAINS))
        self.assertTrue(host_matches("AD.DOUBLECLICK.NET.", TRACKER_DOMAINS))
        self.assertFalse(host_matches("notdoubleclick.net", TRACKER_DOMAINS))
        self.assertFalse(host_matches("doubleclick.net.evil.com", TRACKER_DOMAINS))
        self.assertFalse(host_matches("", TRACKER_DOMAINS))

    def test_is_blocked_host_priorities(self):
        self.assertEqual(is_blocked_host("stats.g.doubleclick.net"), (True, "tracker"))
        self.assertEqual(is_blocked_host("example.com"), (False, ""))
        # La lista propia tiene prioridad sobre la integrada.
        self.assertEqual(
            is_blocked_host("doubleclick.net", builtin=True, custom=["doubleclick.net"]),
            (True, "custom"),
        )
        self.assertEqual(is_blocked_host("example.com", custom=["example.com"]), (True, "custom"))
        self.assertEqual(
            is_blocked_host("sub.example.com", custom=["example.com"]), (True, "custom")
        )
        # Con el bloqueo integrado desactivado solo actúa la lista propia.
        self.assertEqual(is_blocked_host("doubleclick.net", builtin=False), (False, ""))
        self.assertEqual(
            is_blocked_host("doubleclick.net", builtin=False, custom=["doubleclick.net"]),
            (True, "custom"),
        )

    def test_upgrade_https_only_public_http(self):
        self.assertEqual(
            upgrade_https_url("http://example.com/a?b=1#c", True),
            "https://example.com/a?b=1#c",
        )
        self.assertEqual(
            upgrade_https_url("http://Example.COM/Path", True), "https://Example.COM/Path"
        )
        self.assertIsNone(upgrade_https_url("https://example.com/", True))
        self.assertIsNone(upgrade_https_url("http://example.com/", False))
        self.assertIsNone(upgrade_https_url("", True))
        self.assertIsNone(upgrade_https_url("about:blank", True))

    def test_upgrade_https_skips_local_hosts(self):
        for url in (
            "http://localhost:8000/",
            "http://app.localhost/",
            "http://192.168.1.10/",
            "http://[::1]:8080/",
            "http://router.local/",
            "http://intranet.internal/",
            "http://127.0.0.1/",
        ):
            self.assertIsNone(upgrade_https_url(url, True), url)

    def test_local_host_and_ip_helpers(self):
        self.assertTrue(is_local_host("localhost"))
        self.assertTrue(is_local_host("sub.localhost"))
        self.assertTrue(is_local_host("10.0.0.1"))
        self.assertTrue(is_local_host("::1"))
        self.assertFalse(is_local_host("example.com"))
        self.assertFalse(is_local_host(""))
        self.assertTrue(is_ip_literal("192.168.0.1"))
        self.assertTrue(is_ip_literal("[2001:db8::1]"))
        self.assertFalse(is_ip_literal("example.com"))

    def test_normalize_block_domain(self):
        cases = {
            "ejemplo.com": "ejemplo.com",
            "WWW.Ejemplo.COM": "ejemplo.com",
            "https://www.ejemplo.com/ruta?x=1": "ejemplo.com",
            "ejemplo.com:8080": "ejemplo.com",
            "sub.ejemplo.com": "sub.ejemplo.com",
            "  ejemplo.com/path  ": "ejemplo.com",
            "ejemplo.com.": "ejemplo.com",
        }
        for raw, expected in cases.items():
            self.assertEqual(normalize_block_domain(raw), expected, raw)
        for raw in ("", "   ", "ejemplo", "localhost", "192.168.1.1", "http://", "con espacio.com", "ejemplo.c0m"):
            self.assertIsNone(normalize_block_domain(raw), raw)

    def test_parse_blocklist(self):
        raw = json.dumps(["Ejemplo.com", "www.ejemplo.com", "otro.org", 5, "mal", None])
        self.assertEqual(parse_blocklist(raw), ["ejemplo.com", "otro.org"])
        self.assertEqual(parse_blocklist("no es json"), [])
        self.assertEqual(parse_blocklist(""), [])
        self.assertEqual(parse_blocklist(None), [])
        self.assertEqual(parse_blocklist('{"a": 1}'), [])
        self.assertEqual(parse_blocklist("[]"), [])

    def test_permission_text_covers_known_types(self):
        for name in (
            "Geolocation",
            "MediaAudioCapture",
            "MediaVideoCapture",
            "MediaAudioVideoCapture",
            "DesktopVideoCapture",
            "Notifications",
            "ClipboardReadWrite",
            "LocalFontsAccess",
        ):
            self.assertIn(name, PERMISSION_TEXT)
        self.assertNotIn("Unknown", PERMISSION_TEXT)


class CatalogTests(unittest.TestCase):
    def test_catalog_is_consistent(self):
        urls = [app["url"] for app in APP_CATALOG]
        self.assertEqual(len(urls), len(set(urls)), "las URL del catálogo deben ser únicas")
        names = [app["name"] for app in APP_CATALOG]
        self.assertEqual(len(names), len(set(names)), "los nombres del catálogo deben ser únicos")
        for app in APP_CATALOG:
            self.assertTrue(app["name"])
            self.assertTrue(app["url"].startswith("https://"), app["url"])
            self.assertIn(app["category"], APP_CATEGORIES, app["name"])
            self.assertRegex(str(app["color"]), r"^#[0-9A-Fa-f]{6}$")
            self.assertTrue(app["glyph"])
            self.assertIsInstance(app["default"], bool)

    def test_catalog_has_more_apps_than_legacy_shortcuts(self):
        self.assertGreater(len(APP_CATALOG), len(DEFAULT_SHORTCUTS))
        self.assertGreaterEqual(len(APP_CATALOG), 25)
        self.assertEqual(sum(1 for app in APP_CATALOG if app["default"]), 8)

    def test_every_category_has_apps_and_accounts_for_legacy_shortcuts(self):
        categories = {app["category"] for app in APP_CATALOG}
        self.assertEqual(categories, set(APP_CATEGORIES))
        legacy = {url for _name, url, _color, _glyph in DEFAULT_SHORTCUTS}
        self.assertTrue(legacy.issubset({app["url"] for app in APP_CATALOG}))

    def test_security_defaults_enabled(self):
        self.assertEqual(DEFAULT_SETTINGS["block_trackers"], "1")
        self.assertEqual(DEFAULT_SETTINGS["https_only"], "1")
        self.assertEqual(DEFAULT_SETTINGS["send_dnt"], "1")
        self.assertEqual(DEFAULT_SETTINGS["clear_on_exit"], "0")
        self.assertEqual(parse_blocklist(DEFAULT_SETTINGS["blocklist"]), [])


if __name__ == "__main__":
    unittest.main()
