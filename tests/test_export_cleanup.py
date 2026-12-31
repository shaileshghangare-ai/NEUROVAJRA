import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from reports.generator import generate_reports


class ExportCleanupTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)

    def test_csv_failure_removes_both_outputs(self):
        with patch.object(csv.DictWriter, "writeheader", side_effect=OSError):
            with self.assertRaises(OSError):
                generate_reports("Sample", self.folder)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_json_failure_removes_partial_file(self):
        with patch("reports.generator.json.dump", side_effect=OSError):
            with self.assertRaises(OSError):
                generate_reports("Sample", self.folder)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_collision_preserves_existing_csv(self):
        old = self.folder / "NEUROVAJRA_example.csv"
        old.write_bytes(b"existing")
        with patch("reports.generator.uuid4") as uid:
            uid.return_value.hex = "example"
            with self.assertRaises(FileExistsError):
                generate_reports("Sample", self.folder)
        self.assertEqual(list(self.folder.iterdir()), [old])
        self.assertEqual(old.read_bytes(), b"existing")
