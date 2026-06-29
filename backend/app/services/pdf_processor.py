import fitz
import io
from docx import Document as DocxDocument


def extract_text_from_pdf(content: bytes) -> str:
    """Extract text from PDF bytes using PyMuPDF (fitz)."""
    try:
        doc = fitz.open(stream=content, filetype="pdf")
        parts = []
        for page in doc:
            parts.append(page.get_text())
        return "\n".join(parts)
    except Exception:
        return ""


def extract_text_from_docx(content: bytes) -> str:
    """Extract text from DOCX bytes using python-docx."""
    try:
        bio = io.BytesIO(content)
        doc = DocxDocument(bio)
        parts = []
        for p in doc.paragraphs:
            parts.append(p.text)
        return "\n".join(parts)
    except Exception:
        return ""


def extract_text_from_file(filename: str, content: bytes) -> str:
    """Dispatch to appropriate extractor based on filename extension."""
    fn = filename.lower()
    if fn.endswith(".pdf"):
        return extract_text_from_pdf(content)
    if fn.endswith(".docx"):
        return extract_text_from_docx(content)
    return ""
