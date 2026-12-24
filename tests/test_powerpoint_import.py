from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pptx import Presentation

from script_text import read_script


class PowerPointImportTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "script.pptx"
        self.deck = Presentation()

    def slide(self):
        return self.deck.slides.add_slide(self.deck.slide_layouts[6])

    def read_deck(self):
        self.deck.save(self.source)
        return read_script(self.source)

    def test_notes_take_precedence_over_visible_text_per_slide(self):
        first = self.slide()
        first.shapes.add_textbox(0, 0, 100, 100).text = "Hidden by notes"
        first.notes_slide.notes_text_frame.text = "Speaker notes"
        self.slide().shapes.add_textbox(0, 0, 100, 100).text = "Second slide"
        self.assertEqual(self.read_deck(), "Speaker notes\n\nSecond slide")

    def test_grouped_shapes_and_merged_table_cells(self):
        slide = self.slide()
        group = slide.shapes.add_group_shape()
        group.shapes.add_textbox(0, 0, 100, 100).text = "Grouped text"
        table = slide.shapes.add_table(1, 2, 0, 0, 100, 100).table
        first = table.cell(0, 0)
        first.merge(table.cell(0, 1))
        first.text = "Merged header"
        self.assertEqual(self.read_deck(), "Grouped text\nMerged header")

    def test_notes_keep_soft_breaks_and_ignore_placeholder_only_notes(self):
        first = self.slide()
        first.notes_slide.notes_text_frame.text = "Opening\vSecond line"
        second = self.slide()
        second.notes_slide.notes_text_frame.text = "…"
        second.shapes.add_textbox(0, 0, 100, 100).text = "Visible fallback"
        self.assertEqual(self.read_deck(), "Opening\nSecond line\n\nVisible fallback")

    def test_skips_blank_slide_content_and_preserves_table_line_breaks(self):
        first = self.slide()
        first.shapes.add_textbox(0, 0, 100, 100).text = "   "
        table = first.shapes.add_table(2, 2, 0, 0, 100, 100).table
        table.cell(0, 1).text = "Table line\vAnother line"
        self.slide()
        self.slide().shapes.add_textbox(0, 0, 100, 100).text = "Closing"
        self.assertEqual(self.read_deck(), "Table line\nAnother line\n\nClosing")
