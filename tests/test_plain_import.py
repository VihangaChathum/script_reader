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

    def test_utf32_byte_order_markers(self):
        from codecs import BOM_UTF32_BE, BOM_UTF32_LE

        for encoding, marker in (("utf-32-le", BOM_UTF32_LE), ("utf-32-be", BOM_UTF32_BE)):
            with self.subTest(encoding=encoding):
                source = self.directory / "script.txt"
                source.write_bytes(marker + "Café".encode(encoding))
                self.assertEqual(read_script(source), "Café")

    def test_rejects_binary_content_renamed_as_text(self):
        source = self.directory / "script.txt"
        source.write_bytes(b"PK\x03\x04\x00not a text document")
        with self.assertRaisesRegex(ValueError, "binary data"):
            read_script(source)

    def test_invalid_text_encoding_has_actionable_error(self):
        source = self.directory / "script.txt"
        source.write_bytes(b"\xff\xfeA")
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            read_script(source)

    def test_empty_or_punctuation_only_files_have_actionable_error(self):
        source = self.directory / "script.txt"
        for contents in (b"", b" \n ", b"---"):
            with self.subTest(contents=contents):
                source.write_bytes(contents)
                with self.assertRaisesRegex(ValueError, "No readable script text"):
                    read_script(source)

    def test_unsupported_file_type_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Choose a TXT"):
            read_script(self.directory / "script.doc")
