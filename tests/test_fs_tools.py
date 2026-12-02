import tempfile
import unittest
from pathlib import Path

import fs_tools


class FileSystemToolsTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_read_file_returns_content_and_metadata(self):
        path = self.root / "resume.txt"
        path.write_text("Python developer", encoding="utf-8")

        result = fs_tools.read_file(str(path))

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "Python developer")
        self.assertEqual(result["metadata"]["extension"], ".txt")
        self.assertEqual(result["metadata"]["name"], "resume.txt")

    def test_read_file_extracts_docx_paragraphs_and_tables(self):
        from docx import Document

        path = self.root / "resume.docx"
        document = Document()
        document.add_paragraph("Python developer")
        table = document.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "Cloud experience"
        document.save(path)

        result = fs_tools.read_file(str(path))

        self.assertTrue(result["success"])
        self.assertIn("Python developer", result["content"])
        self.assertIn("Cloud experience", result["content"])

    def test_read_file_accepts_pdf(self):
        from pypdf import PdfWriter

        path = self.root / "resume.pdf"
        writer = PdfWriter()
        writer.add_blank_page(width=72, height=72)
        with path.open("wb") as file:
            writer.write(file)

        result = fs_tools.read_file(str(path))

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "")

    def test_read_file_reports_missing_and_unsupported_files(self):
        missing = fs_tools.read_file(str(self.root / "missing.pdf"))
        unsupported_path = self.root / "notes.csv"
        unsupported_path.write_text("notes", encoding="utf-8")
        unsupported = fs_tools.read_file(str(unsupported_path))

        self.assertFalse(missing["success"])
        self.assertFalse(unsupported["success"])
        self.assertIn("Unsupported file type", unsupported["error"])

    def test_read_file_reports_corrupt_documents(self):
        broken_pdf = self.root / "broken.pdf"
        broken_pdf.write_bytes(b"not a PDF")
        broken_docx = self.root / "broken.docx"
        broken_docx.write_bytes(b"not a DOCX")

        pdf_result = fs_tools.read_file(str(broken_pdf))
        docx_result = fs_tools.read_file(str(broken_docx))

        self.assertFalse(pdf_result["success"])
        self.assertIn("Unable to read PDF", pdf_result["error"])
        self.assertFalse(docx_result["success"])
        self.assertIn("Unable to read DOCX", docx_result["error"])

    def test_list_files_filters_extension_case_insensitively(self):
        (self.root / "b.PDF").write_bytes(b"pdf")
        (self.root / "a.txt").write_text("text", encoding="utf-8")

        files = fs_tools.list_files(str(self.root), ".pdf")

        self.assertEqual([item["name"] for item in files], ["b.PDF"])
        self.assertIn("size_bytes", files[0])
        self.assertIn("modified_at", files[0])

    def test_write_file_creates_parent_directories(self):
        target = self.root / "nested" / "summary.txt"

        result = fs_tools.write_file(str(target), "A short summary")

        self.assertTrue(result["success"])
        self.assertEqual(target.read_text(encoding="utf-8"), "A short summary")
        self.assertEqual(result["bytes_written"], len("A short summary"))

    def test_search_is_case_insensitive_and_returns_context(self):
        target = self.root / "resume.txt"
        target.write_text("Experience with PYTHON and Python.", encoding="utf-8")

        result = fs_tools.search_in_file(str(target), "python")

        self.assertTrue(result["success"])
        self.assertEqual(result["match_count"], 2)
        self.assertEqual([item["match"] for item in result["matches"]], ["PYTHON", "Python"])
        self.assertIn("Experience with", result["matches"][0]["context"])

    def test_search_rejects_empty_keyword(self):
        result = fs_tools.search_in_file(str(self.root / "resume.txt"), "")

        self.assertFalse(result["success"])
        self.assertIn("cannot be empty", result["error"])


if __name__ == "__main__":
    unittest.main()
