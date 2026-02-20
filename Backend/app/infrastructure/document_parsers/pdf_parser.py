"""PDF document parser using PyPDF2."""

from app.core.logging import get_logger
from app.infrastructure.document_parsers.base import DocumentParser

logger = get_logger(__name__)


class PDFParser(DocumentParser):
    def supports(self, file_type: str) -> bool:
        return file_type.lower() == ".pdf"

    def parse(self, file_path: str) -> list[dict]:
        from PyPDF2 import PdfReader

        try:
            reader = PdfReader(file_path)
        except Exception as e:
            raise ValueError(f"Failed to read PDF: {e}") from e

        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if not text.strip():
                logger.warning("PDF page %d is empty (may be scanned image)", i + 1)
            pages.append({
                "content": text,
                "page_number": i + 1,
                "metadata": {"source": file_path, "total_pages": len(reader.pages)},
            })
        return pages



"""
PDF Document Parser

TODO (Milestone 4):
- Implement DocumentParser ABC for PDF files
- Uses PyPDF2 to extract text from PDF pages
- parse():
    - Open PDF with PyPDF2.PdfReader
    - Iterate through pages, extract text from each
    - Return list of { content, page_number, metadata }
    - Handle encrypted PDFs (raise clear error)
    - Handle empty pages (skip or note in metadata)
- supports(): return file_type == ".pdf"

Notes:
- Text extraction quality varies by PDF type
- Scanned PDFs (images) will return empty text — log warning
- Preserve page breaks for accurate citation page numbers
- Target: >95% text extraction accuracy on well-formed PDFs
"""