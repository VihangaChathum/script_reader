from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from docx import Document

from script_text import read_script


class WordImportTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "script.docx"
        self.document = Document()

    def read_document(self):
        self.document.save(self.source)
        return read_script(self.source)

    def test_paragraphs_and_tables_follow_document_order(self):
        self.document.add_paragraph("Opening")
        table = self.document.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "First cell"
        table.cell(0, 1).text = "Second cell"
        self.document.add_paragraph("Closing")
        self.assertEqual(self.read_document(), "Opening\nFirst cell Second cell\nClosing")
