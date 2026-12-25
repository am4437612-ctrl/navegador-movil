import unittest

from PySide6.QtCore import QUrl
from PySide6.QtWebEngineCore import QWebEngineLoadingInfo

from browser.mainwindow import MainWindow, _is_blank_url


ED = QWebEngineLoadingInfo.ErrorDomain


class DescribeLoadErrorTests(unittest.TestCase):
    def test_dns_domain(self):
        title, text = MainWindow._describe_load_error(ED.DnsErrorDomain, -105)
        self.assertEqual(title, "No se encontró el servidor")
        self.assertIn("dirección", text)

    def test_name_not_resolved_code(self):
        title, _ = MainWindow._describe_load_error(ED.NoErrorDomain, -105)
        self.assertEqual(title, "No se encontró el servidor")

    def test_internet_disconnected(self):
        title, _ = MainWindow._describe_load_error(ED.ConnectionErrorDomain, -106)
        self.assertEqual(title, "Sin conexión a Internet")

    def test_timeout(self):
        for code in (-7, -118):
            title, _ = MainWindow._describe_load_error(ED.ConnectionErrorDomain, code)
            self.assertEqual(title, "El sitio tardó demasiado en responder")

    def test_connection_refused(self):
        title, _ = MainWindow._describe_load_error(ED.ConnectionErrorDomain, -102)
        self.assertEqual(title, "El sitio rechazó la conexión")

    def test_certificate_error(self):
        title, text = MainWindow._describe_load_error(ED.CertificateErrorDomain, -202)
        self.assertEqual(title, "Conexión no segura")
        self.assertIn("certificado", text)

    def test_generic_connection_error(self):
        title, _ = MainWindow._describe_load_error(ED.ConnectionErrorDomain, -101)
        self.assertEqual(title, "No se puede conectar con el sitio")

    def test_blocked_by_client(self):
        title, _ = MainWindow._describe_load_error(ED.NoErrorDomain, -20)
        self.assertEqual(title, "No se pudo cargar la página")

    def test_http_error_domain_is_not_a_network_error(self):
        title, _ = MainWindow._describe_load_error(ED.HttpStatusCodeDomain, 404)
        self.assertEqual(title, "No se pudo cargar la página")


class BlankUrlTests(unittest.TestCase):
    def test_blank_values(self):
        self.assertTrue(_is_blank_url(None))
        self.assertTrue(_is_blank_url(""))
        self.assertTrue(_is_blank_url("about:blank"))
        self.assertTrue(_is_blank_url(QUrl("about:blank")))
        self.assertTrue(_is_blank_url(QUrl()))

    def test_real_values(self):
        self.assertFalse(_is_blank_url("https://example.com"))
        self.assertFalse(_is_blank_url(QUrl("https://example.com/")))


if __name__ == "__main__":
    unittest.main()
