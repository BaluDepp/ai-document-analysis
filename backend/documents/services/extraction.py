"""Text extraction for PDF, DOCX and TXT files."""
import pymupdf  # PyMuPDF
import docx

class ExtractionError(Exception):
    """Raised with a user-friendly message when extraction fails."""

def extract_pdf(path):
    try:
        doc = pymupdf.open(path)
    except Exception:
        raise ExtractionError("The PDF is corrupted or could not be opened.")
    try:
        if doc.needs_pass:
            raise ExtractionError("The PDF is password-protected.")
        pages = [page.get_text("text") for page in doc]
        return "\n\n".join(pages), len(pages)
    finally:
        doc.close()

def extract_docx(path):
    try:
        d = docx.Document(path)
    except Exception:
        raise ExtractionError("The DOCX file is corrupted or could not be opened.")
    parts = [p.text for p in d.paragraphs if p.text.strip()]
    for table in d.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n\n".join(parts), 0

def extract_txt(path):
    with open(path, "rb") as fh:
        data = fh.read()
    for enc in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        try:
            return data.decode(enc), 0
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ExtractionError("Could not decode the text file.")

EXTRACTORS = {"pdf": extract_pdf, "docx": extract_docx, "txt": extract_txt}

def extract_text(path, file_type):
    extractor = EXTRACTORS.get(file_type)
    if not extractor:
        raise ExtractionError(f"Unsupported format: {file_type}")
    text, pages = extractor(path)
    if not text or not text.strip():
        raise ExtractionError(
            "No readable text found. If this is a scanned PDF, it needs OCR, which is not supported yet.")
    return text, pages
