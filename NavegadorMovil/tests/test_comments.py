import unittest
from urllib.parse import parse_qs, urlsplit

from browser import config
from browser.comments import (
    comment_body,
    comment_email_text,
    comment_mailto,
    comment_subject,
    mailto_url,
)


class CommentMailTests(unittest.TestCase):
    def test_contact_constants(self):
        self.assertEqual(config.CONTACT_EMAIL, "am4437612@gmail.com")
        self.assertIn("@", config.CONTACT_EMAIL)
        self.assertTrue(config.OFFICIAL_SITE.startswith("https://"))
        self.assertIn("Sugerencia", config.COMMENT_KINDS)
        self.assertIn("Otro", config.COMMENT_KINDS)
        self.assertGreaterEqual(config.COMMENT_MAX_LENGTH, 500)

    def test_subject_truncates_and_normalizes(self):
        self.assertEqual(comment_subject("Sugerencia", ""), "[Navegador Móvil] Sugerencia")
        largo = "hola   mundo " + "x" * 80
        asunto = comment_subject("Error", largo)
        self.assertTrue(asunto.startswith("[Navegador Móvil] Error: hola mundo x"))
        self.assertTrue(asunto.endswith("…"))
        self.assertLessEqual(len(asunto), len("[Navegador Móvil] Error: ") + 48)

    def test_body_includes_contact_and_signature(self):
        body = comment_body("Me encanta", "yo@example.com")
        self.assertIn("Me encanta", body)
        self.assertIn("Contacto para responderte: yo@example.com", body)
        self.assertIn("Navegador Móvil", body)
        self.assertNotIn("Contacto para responderte", comment_body("Solo texto"))

    def test_mailto_encoding(self):
        url = comment_mailto("Sugerencia", "Añadir modo lectura & más", "yo@example.com")
        self.assertTrue(url.startswith("mailto:am4437612@gmail.com?"))
        parts = urlsplit(url)
        self.assertEqual(parts.scheme, "mailto")
        self.assertEqual(parts.path, "am4437612@gmail.com")
        self.assertNotIn(" ", url)
        self.assertIn("%20", url)
        self.assertIn("%26", url)
        self.assertIn("%C3%B1", url)
        qs = parse_qs(parts.query)
        self.assertIn("Añadir modo lectura & más", qs["subject"][0])
        self.assertIn("Añadir modo lectura & más", qs["body"][0])

    def test_mailto_without_body(self):
        self.assertEqual(mailto_url("a@b.c"), "mailto:a@b.c")
        self.assertEqual(mailto_url("a@b.c", "Hola"), "mailto:a@b.c?subject=Hola")

    def test_email_text_copy(self):
        txt = comment_email_text("Pregunta", "¿Cómo va?", "")
        self.assertIn("Para: am4437612@gmail.com", txt)
        self.assertIn("Asunto: [Navegador Móvil] Pregunta: ¿Cómo va?", txt)
        self.assertIn("—\nEnviado desde Navegador Móvil", txt)


if __name__ == "__main__":
    unittest.main()
