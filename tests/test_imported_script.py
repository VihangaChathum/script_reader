from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from script_text import Script, read_script


class ImportedScriptTests(unittest.TestCase):
    def test_imported_lines_and_recognition_order(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "script.txt"
            source.write_bytes("Let’s go.\nThis is line two.".encode("utf-8-sig"))
            script = Script(read_script(source))

        self.assertEqual(script.lines, ["Let’s go.", "This is line two."])
        self.assertEqual(script.line_starts, [0, 2])
        self.assertEqual(script.match(0, "lets go this"), [0, 1, 2])
        self.assertEqual(script.match(2, "this is line to", final=True), [2, 3, 4, 5])

    def test_partial_recognition_does_not_skip_script_words(self):
        script = Script("Pause here for the answer.")
        self.assertEqual(script.match(1, "for the answer"), [])
        self.assertEqual(script.match(1, "for the answer", final=True), [2, 3, 4])
