import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from browser.config import APP_CATALOG, CUSTOM_APP_CATEGORY
from browser.storage import Database


class DatabaseAppsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "data.db")

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_sync_apps_is_idempotent_and_keeps_user_changes(self):
        added = self.db.sync_apps(APP_CATALOG)
        self.assertEqual(added, len(APP_CATALOG))
        self.assertEqual(self.db.sync_apps(APP_CATALOG), 0)
        self.assertEqual(self.db.app_count(), len(APP_CATALOG))
        self.assertEqual(self.db.app_count(only_pinned=True), 8)

        # Desfijar una app del catálogo se conserva tras sincronizar de nuevo.
        self.db.set_app_pinned("https://www.google.com", False)
        self.assertEqual(self.db.sync_apps(APP_CATALOG), 0)
        self.assertFalse(self.db.get_app("https://www.google.com")["pinned"])
        self.assertEqual(self.db.app_count(only_pinned=True), 7)

        # Un catálogo más pequeño no borra filas existentes.
        self.assertEqual(self.db.sync_apps(APP_CATALOG[:3]), 0)
        self.assertEqual(self.db.app_count(), len(APP_CATALOG))

        # Volver a fijar funciona con toggle_pinned.
        self.assertTrue(self.db.toggle_app_pinned("https://www.google.com"))
        self.assertEqual(self.db.app_count(only_pinned=True), 8)
        self.assertIsNone(self.db.toggle_app_pinned("https://no-existe.example"))

    def test_pinned_apps_order_and_filters(self):
        self.db.sync_apps(APP_CATALOG)
        self.db.set_app_pinned("https://www.google.com", False)
        pinned = self.db.pinned_apps()
        self.assertEqual(len(pinned), 7)
        self.assertTrue(all(app["pinned"] == 1 for app in pinned))
        self.assertNotIn("https://www.google.com", [app["url"] for app in pinned])
        # Las fijadas por defecto conservan el orden del catálogo.
        self.assertEqual(pinned[0]["name"], "Instagram")
        self.assertEqual(pinned[-1]["name"], "Wikipedia")

        social = self.db.list_apps(category="Redes sociales")
        self.assertEqual([app["name"] for app in social], ["Instagram", "X", "Facebook", "TikTok", "Reddit", "Pinterest", "LinkedIn"])
        self.assertEqual(self.db.app_categories(), ["Buscadores", "Redes sociales", "Mensajería", "Vídeo y música", "Compras", "Productividad", "Información", "Viajes", "Ocio"])

        search = self.db.list_apps(query="whats")
        self.assertEqual([app["name"] for app in search], ["WhatsApp"])
        self.assertEqual(self.db.list_apps(query="100%_"), [])
        self.assertEqual([app["name"] for app in self.db.list_apps(query="100%")], [])

    def test_custom_apps_lifecycle(self):
        self.db.sync_apps(APP_CATALOG)
        created = self.db.add_custom_app("Mi correo", "https://correo.ejemplo.com", "#123456", "M")
        self.assertTrue(created)
        app = self.db.get_app("https://correo.ejemplo.com")
        self.assertEqual(app["name"], "Mi correo")
        self.assertEqual(app["category"], CUSTOM_APP_CATEGORY)
        self.assertEqual(app["pinned"], 1)
        self.assertEqual(app["is_custom"], 1)
        self.assertEqual(self.db.app_count(only_pinned=True), 9)
        self.assertIn(CUSTOM_APP_CATEGORY, self.db.app_categories())
        custom_only = self.db.list_apps(category=CUSTOM_APP_CATEGORY)
        self.assertEqual([a["name"] for a in custom_only], ["Mi correo"])
        self.assertEqual([a["name"] for a in self.db.list_apps(category=CUSTOM_APP_CATEGORY, query="correo")], ["Mi correo"])
        self.assertEqual(self.db.list_apps(category=CUSTOM_APP_CATEGORY, query="otra"), [])

        # Añadir de nuevo actualiza nombre/color/glifo y vuelve a fijar, sin duplicar.
        self.db.set_app_pinned("https://correo.ejemplo.com", False)
        created_again = self.db.add_custom_app("Correo nuevo", "https://correo.ejemplo.com", "#654321", "C")
        self.assertFalse(created_again)
        app = self.db.get_app("https://correo.ejemplo.com")
        self.assertEqual(app["name"], "Correo nuevo")
        self.assertEqual(app["color"], "#654321")
        self.assertEqual(app["glyph"], "C")
        self.assertEqual(app["pinned"], 1)
        self.assertEqual(self.db.app_count(), len(APP_CATALOG) + 1)

        # Las apps del catálogo no se pueden eliminar; las personalizadas sí.
        self.assertFalse(self.db.remove_custom_app("https://www.google.com"))
        self.assertIsNotNone(self.db.get_app("https://www.google.com"))
        self.assertTrue(self.db.remove_custom_app("https://correo.ejemplo.com"))
        self.assertIsNone(self.db.get_app("https://correo.ejemplo.com"))
        self.assertFalse(self.db.remove_custom_app("https://correo.ejemplo.com"))
        self.assertNotIn(CUSTOM_APP_CATEGORY, self.db.app_categories())
        self.assertEqual(self.db.app_count(), len(APP_CATALOG))

    def test_apps_survive_reopen(self):
        self.db.sync_apps(APP_CATALOG)
        self.db.add_custom_app("Mi app", "https://app.ejemplo.com", "#000000", "A")
        self.db.set_app_pinned("https://www.youtube.com", False)
        path = self.db.path
        self.db.close()
        self.db = Database(path)
        self.assertEqual(self.db.app_count(), len(APP_CATALOG) + 1)
        self.assertFalse(self.db.get_app("https://www.youtube.com")["pinned"])
        self.assertTrue(self.db.get_app("https://app.ejemplo.com")["is_custom"])
        self.assertEqual(self.db.sync_apps(APP_CATALOG), 0)


class DatabasePermissionsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "data.db")

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_site_permissions_crud(self):
        origin = "https://ejemplo.com"
        self.assertIsNone(self.db.get_site_permission(origin, "Geolocation"))
        self.db.set_site_permission(origin, "Geolocation", "allow", ts=100)
        self.assertEqual(self.db.get_site_permission(origin, "Geolocation"), "allow")
        self.db.set_site_permission(origin, "Geolocation", "deny", ts=200)
        self.assertEqual(self.db.get_site_permission(origin, "Geolocation"), "deny")
        self.assertEqual(self.db.permission_count(), 1)

        self.db.set_site_permission(origin, "Notifications", "allow", ts=300)
        rows = self.db.list_site_permissions()
        self.assertEqual([(r["origin"], r["permission"], r["decision"], r["updated_at"]) for r in rows], [(origin, "Notifications", "allow", 300), (origin, "Geolocation", "deny", 200)])

        self.db.clear_site_permission(origin, "Geolocation")
        self.assertIsNone(self.db.get_site_permission(origin, "Geolocation"))
        self.assertEqual(self.db.permission_count(), 1)
        self.db.clear_site_permissions()
        self.assertEqual(self.db.list_site_permissions(), [])
        self.assertEqual(self.db.permission_count(), 0)

    def test_site_permissions_validation(self):
        with self.assertRaises(ValueError):
            self.db.set_site_permission("https://a.com", "Geolocation", "maybe")

    def test_settings_roundtrip_for_security_keys(self):
        blocklist = json.dumps(["ejemplo.com"])
        self.db.set_setting("blocklist", blocklist)
        self.db.set_setting("https_only", "0")
        self.db.set_setting("clear_on_exit", "1")
        all_settings = self.db.all_settings()
        self.assertEqual(all_settings["blocklist"], blocklist)
        self.assertEqual(all_settings["https_only"], "0")
        self.assertEqual(all_settings["clear_on_exit"], "1")


if __name__ == "__main__":
    unittest.main()
