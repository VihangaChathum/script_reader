from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from script_text import read_script


class PlainImportTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def test_windows_text_encodings(self):
        for encoding in ("utf-8", "utf-8-sig", "utf-16", "cp1252"):
            with self.subTest(encoding=encoding):
                source = self.directory / "Script.TXT"
                source.write_bytes("Café".encode(encoding))
                self.assertEqual(read_script(source), "Café")

    def test_markdown_is_imported_as_editable_source(self):
        source = self.directory / "script.md"
        source.write_bytes(b"# Opening\nA **short** script.")
        self.assertEqual(read_script(source), "# Opening\nA **short** script.")

    def test_mixed_line_endings_are_normalized(self):
        for suffix in ("txt", "md"):
            with self.subTest(suffix=suffix):
                source = self.directory / f"script.{suffix}"
                source.write_bytes(b"One\r\nTwo\rThree\n")
                self.assertEqual(read_script(source), "One\nTwo\nThree\n")
