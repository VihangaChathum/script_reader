from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from script_text import read_script


def add_text_page(writer, text):
    page = writer.add_blank_page(200, 200)
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            })
        })
    })
    contents = DecodedStreamObject()
    contents.set_data(f"BT /F1 12 Tf 10 180 Td ({text}) Tj ET".encode("ascii"))
    page.replace_contents(contents)


class PdfImportTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "script.pdf"
        self.writer = PdfWriter()

    def read_pdf(self):
        self.writer.write(self.source)
        return read_script(self.source)

    def test_page_order(self):
        add_text_page(self.writer, "Opening page")
        add_text_page(self.writer, "Closing page")
        self.assertEqual(self.read_pdf(), "Opening page\n\nClosing page")

    def test_password_protected_pdf_has_actionable_error(self):
        add_text_page(self.writer, "Locked page")
        self.writer.encrypt("presenter-only")
        with self.assertRaisesRegex(ValueError, "requires a password"):
            self.read_pdf()

    def test_skips_blank_pdf_pages_and_releases_the_file(self):
        self.writer.add_blank_page(200, 200)
        add_text_page(self.writer, "Opening")
        self.writer.add_blank_page(200, 200)
        add_text_page(self.writer, "Closing")
        self.writer.add_blank_page(200, 200)
        self.assertEqual(self.read_pdf(), "Opening\n\nClosing")
        self.source.unlink()

    def test_no_text_pdf_suggests_a_text_copy(self):
        self.writer.add_blank_page(200, 200)
        with self.assertRaisesRegex(ValueError, "text copy"):
            self.read_pdf()
