from pathlib import Path

import fitz
from docx import Document as DocxDocument


class DocumentParser:
    @staticmethod
    def parse(file_path: str) -> str:
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            return DocumentParser._parse_pdf(file_path)
        if suffix == ".docx":
            return DocumentParser._parse_docx(file_path)
        if suffix in {".md", ".txt"}:
            return path.read_text(encoding="utf-8", errors="ignore")

        raise ValueError(f"Unsupported file type: {suffix}")

    @staticmethod
    def _parse_pdf(file_path: str) -> str:
        doc = fitz.open(file_path)
        pages = [page.get_text("text") for page in doc]
        doc.close()
        return "\n\n".join(pages)

    @staticmethod
    def _parse_docx(file_path: str) -> str:
        doc = DocxDocument(file_path)
        return "\n".join(para.text for para in doc.paragraphs if para.text.strip())
