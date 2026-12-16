import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fetch_releases import snapshot, source


class SnapshotTest(unittest.TestCase):
    day = date(2024, 4, 10)

    def test_emergency_urls(self):
        self.assertIn("%C2%BE", source(date(2020, 3, 13)))
        self.assertTrue(source(date(2020, 3, 27)).endswith("/press-release-2020-03-27/"))

    @patch("fetch_releases.urlopen")
    def test_cache_and_integrity(self, fetch):
        page = b'<meta name="publication_date" content="2024-04-10"/>'
        fetch.return_value.__enter__.return_value.read.return_value = page
        with TemporaryDirectory() as folder:
            path = Path(folder)
            first = snapshot(self.day, path)
            self.assertEqual(snapshot(self.day, path), first)
            fetch.assert_called_once()
            file = path / "2024-04-10.json"
            file.write_text(file.read_text().replace("meta", "edited"))
            with self.assertRaisesRegex(ValueError, "checksum"):
                snapshot(self.day, path)

    @patch("fetch_releases.urlopen")
    def test_wrong_day_is_never_saved(self, fetch):
        fetch.return_value.__enter__.return_value.read.return_value = (
            b'<meta name="publication_date" content="2024-06-05"/>'
        )
        with TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, "publication date"):
                snapshot(self.day, Path(folder))
            self.assertFalse(list(Path(folder).iterdir()))
