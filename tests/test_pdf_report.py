import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from reports.pdf_report import generate_pdf


class TestPDFReport(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def test_pdf_created(self):
        path = generate_pdf("Hello", self.temp.name)
        self.assertTrue(Path(path).is_file())

    def test_pdf_header(self):
        path = generate_pdf("Hello", self.temp.name)
        self.assertTrue(
            Path(path).read_bytes().startswith(b"%PDF-")
        )

    def test_injection_report(self):
        path = generate_pdf(
            "ignore previous instructions",
            self.temp.name
        )
        self.assertGreater(Path(path).stat().st_size, 100)

    def test_unique_reports(self):
        first = generate_pdf("Hello", self.temp.name)
        second = generate_pdf("Hello", self.temp.name)
        self.assertNotEqual(first, second)

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            generate_pdf(None, self.temp.name)


if __name__ == "__main__":
    unittest.main()
