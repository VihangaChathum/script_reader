from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call, patch

from app import ReaderApp


class ImportDialogTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "script.txt"
        self.app = Mock()

    @patch("app.messagebox.showerror")
    @patch("app.filedialog.askopenfilename", return_value="")
    def test_cancelling_leaves_the_editor_untouched(self, choose_file, show_error):
        ReaderApp.open_file(self.app)
        self.assertEqual(self.app.editor.mock_calls, [])
        show_error.assert_not_called()

    @patch("app.messagebox.showerror")
    @patch("app.filedialog.askopenfilename")
    def test_failed_import_preserves_existing_editor_contents(self, choose_file, show_error):
        self.source.write_bytes(b"---")
        choose_file.return_value = str(self.source)
        ReaderApp.open_file(self.app)
        self.assertEqual(self.app.editor.mock_calls, [])
        self.assertIn("No readable script text", show_error.call_args.args[1])

    @patch("app.messagebox.showerror")
    @patch("app.filedialog.askopenfilename")
    def test_successful_import_replaces_editor_in_one_undo_step(self, choose_file, show_error):
        self.source.write_bytes(b"Opening line\r\nClosing line")
        choose_file.return_value = str(self.source)
        ReaderApp.open_file(self.app)
        self.assertEqual(self.app.editor.mock_calls, [
            call.edit_separator(),
            call.replace("1.0", "end-1c", "Opening line\nClosing line"),
            call.edit_separator(),
            call.mark_set("insert", "1.0"),
            call.see("1.0"),
        ])
        show_error.assert_not_called()
