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

    def test_merged_cells_are_read_once_across_rows_and_columns(self):
        table = self.document.add_table(rows=2, cols=3)
        table.cell(0, 0).merge(table.cell(1, 1)).text = "Merged"
        table.cell(0, 2).text = "Repeat"
        table.cell(1, 2).text = "Repeat"
        self.assertEqual(self.read_document(), "Merged Repeat\nRepeat")

    def test_nested_table_is_read_between_surrounding_paragraphs(self):
        cell = self.document.add_table(rows=1, cols=1).cell(0, 0)
        cell.text = "Before"
        cell.add_table(rows=1, cols=1).cell(0, 0).text = "Nested"
        cell.add_paragraph("After")
        self.assertEqual(self.read_document(), "Before\nNested\nAfter")
