"""Import scripts and match recognized speech to their reading order."""

import codecs
import re
import textwrap
import unicodedata
from dataclasses import dataclass
from pathlib import Path


WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
HOMOPHONES = {
    "too": "to",
    "two": "to",
    "their": "there",
    "theyre": "there",
    "youre": "your",
}


def normalize(word):
    folded = unicodedata.normalize("NFKD", word.casefold())
    letters = "".join(character for character in folded if character.isalnum())
    return HOMOPHONES.get(letters, letters)


@dataclass(frozen=True)
class ScriptWord:
    line: int
    start: int
    end: int
    value: str


class Script:
    def __init__(self, text):
        self.lines = []
        self.words = []
        self.line_starts = []
        for paragraph in text.splitlines():
            for line in textwrap.wrap(paragraph, 72, break_long_words=False,
                                      break_on_hyphens=False):
                matches = list(WORD.finditer(line))
                if not matches:
                    continue
                self.line_starts.append(len(self.words))
                self.words.extend(
                    ScriptWord(len(self.lines), match.start(), match.end(), normalize(match[0]))
                    for match in matches
                )
                self.lines.append(line)

    def match(self, cursor, speech, *, final=False):
        """Return only the script indices matched in this utterance."""
        spoken = [normalize(match[0]) for match in WORD.finditer(speech)]
        matched = []
        for index, word in enumerate(spoken):
            if cursor == len(self.words):
                break
            if word == self.words[cursor].value:
                matched.append(cursor)
                cursor += 1
                continue
            # A short confirmed phrase can recover from an unrecognized script word.
            # Leave any skipped words visible without a strikethrough.
            anchor = spoken[index:index + 3]
            if final and len(anchor) == 3:
                for candidate in range(cursor + 1, min(cursor + 4, len(self.words) - 2)):
                    if anchor == [item.value for item in self.words[candidate:candidate + 3]]:
                        matched.append(candidate)
                        cursor = candidate + 1
                        break
        return matched


def _decode_plain(data):
    # The little-endian UTF-32 marker starts with the UTF-16 marker.
    if data.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        return data.decode("utf-32")
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")


def _word_text(container):
    from docx.table import Table

    for block in container.iter_inner_content():
        if isinstance(block, Table):
            yield from _word_table_rows(block)
        else:
            yield block.text


def _word_table_rows(table):
    seen_cells = set()
    for row in table.rows:
        texts = []
        for cell in row.cells:
            # The same underlying cell occupies every merged grid position.
            if cell._tc not in seen_cells:
                seen_cells.add(cell._tc)
                texts.append("\n".join(part for part in _word_text(cell) if part.strip()))
        if texts:
            yield " ".join(texts)


def _slide_text(shapes):
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _slide_text(shape.shapes)
        elif shape.has_text_frame:
            text = shape.text.replace("\v", "\n").strip()
            if text:
                yield text
        elif shape.has_table:
            for row in shape.table.rows:
                cells = (cell.text.replace("\v", "\n").strip()
                         for cell in row.cells if not cell.is_spanned)
                text = " ".join(cell for cell in cells if cell)
                if text:
                    yield text


def read_script(path):
    """Load editable, readable script text from a supported file."""
    path = Path(path)
    text = _read_script(path)
    if not WORD.search(text):
        if path.suffix.lower() == ".pdf":
            raise ValueError("No readable text was found in this PDF. Paste the script from a text copy.")
        raise ValueError("No readable script text was found in this file.")
    return text


def _read_script(path):
    extension = path.suffix.lower()
    if extension in {".txt", ".md"}:
        try:
            text = _decode_plain(path.read_bytes())
        except UnicodeDecodeError as error:
            raise ValueError("Could not decode this text file. Save a copy as UTF-8 and try again.") from error
        if any(unicodedata.category(character) == "Cc" and character not in "\t\r\n\f"
               for character in text):
            raise ValueError("This file contains binary data. Open a plain text copy or paste the script.")
        return text.replace("\r\n", "\n").replace("\r", "\n")
    if extension == ".docx":
        from docx import Document

        return "\n".join(_word_text(Document(path)))
    if extension == ".pptx":
        from pptx import Presentation

        slides = []
        for slide in Presentation(path).slides:
            notes = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
            notes_text = notes.text.replace("\v", "\n").strip() if notes else ""
            slide_text = notes_text if WORD.search(notes_text) else "\n".join(_slide_text(slide.shapes))
            if slide_text:
                slides.append(slide_text)
        return "\n\n".join(slides)
    if extension == ".pdf":
        from pypdf import PdfReader
        from pypdf.errors import FileNotDecryptedError

        try:
            with path.open("rb") as source:
                pages = (page.extract_text().strip() for page in PdfReader(source).pages)
                return "\n\n".join(page for page in pages if page)
        except FileNotDecryptedError as error:
            raise ValueError("This PDF requires a password. Open an unlocked copy or paste the script.") from error
    raise ValueError("Choose a TXT, Markdown, Word, PowerPoint, or text-based PDF file.")
