import tempfile
import unittest
from pathlib import Path
from argus_assistant.research import extract, search

class ResearchTests(unittest.TestCase):
    def test_text_and_source_locations(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.txt"
            path.write_text("Hello\nUniversity research notes\n", encoding="utf-8")
            result = search(extract(path), "research")
            self.assertEqual(result[0].source, "example.txt")
            self.assertEqual(result[0].location, "line 2")
    def test_docx_and_xlsx(self):
        from docx import Document
        from openpyxl import Workbook
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            doc = Document()
            doc.add_paragraph("Example paragraph")
            doc.save(path / "doc.docx")
            self.assertEqual(extract(path / "doc.docx")[0].text, "Example paragraph")
            sheet = Workbook()
            sheet.active.append(["Example", 4])
            sheet.save(path / "sheet.xlsx")
            self.assertIn("Example | 4", extract(path / "sheet.xlsx")[0].text)
