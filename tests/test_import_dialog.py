from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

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
        self.app.editor.assert_not_called()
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
