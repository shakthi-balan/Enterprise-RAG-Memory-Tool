"""Document parser base class, factory, and text chunking utility."""

from abc import ABC, abstractmethod

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class DocumentParser(ABC):
    @abstractmethod
    def parse(self, file_path: str) -> list[dict]:
        """Parse a document and return pages/sections.
        Returns: [{ content: str, page_number: int | None, metadata: dict }]
        """

    @abstractmethod
    def supports(self, file_type: str) -> bool:
        """Check if this parser handles the given file extension."""


def get_parser(file_type: str) -> DocumentParser:
    """Factory — returns the correct parser for a file extension."""
    from app.infrastructure.document_parsers.pdf_parser import PDFParser
    from app.infrastructure.document_parsers.docx_parser import DOCXParser
    from app.infrastructure.document_parsers.txt_parser import TXTParser
    from app.infrastructure.document_parsers.xlsx_parser import XLSXParser
    from app.infrastructure.document_parsers.pptx_parser import PPTXParser

    parsers: list[DocumentParser] = [PDFParser(), DOCXParser(), TXTParser(), XLSXParser(), PPTXParser()]
    for parser in parsers:
        if parser.supports(file_type):
            return parser
    raise ValueError(f"No parser available for file type: {file_type}")


def _estimate_tokens(text: str) -> int:
    """Rough token estimate — ~4 chars per token for English text."""
    return max(1, len(text) // 4)


def chunk_text(
    pages: list[dict],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[dict]:
    """Split parsed pages into overlapping chunks.

    Args:
        pages: Output of DocumentParser.parse()
        chunk_size: Target tokens per chunk (default from config)
        chunk_overlap: Overlap tokens between chunks (default from config)

    Returns: [{ content, chunk_index, page_number, token_count, metadata }]
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

    # Convert token targets to approximate character counts
    size_chars = chunk_size * 4
    overlap_chars = chunk_overlap * 4

    chunks: list[dict] = []
    chunk_index = 0

    for page in pages:
        text = page["content"]
        page_number = page.get("page_number")
        metadata = page.get("metadata", {})

        if not text or not text.strip():
            continue

        # Split large pages into chunks with overlap
        start = 0
        while start < len(text):
            end = start + size_chars

            # Try to break at a sentence/paragraph boundary
            if end < len(text):
                # Look for paragraph break first, then sentence break
                for sep in ["\n\n", "\n", ". ", "? ", "! "]:
                    boundary = text.rfind(sep, start + size_chars // 2, end)
                    if boundary != -1:
                        end = boundary + len(sep)
                        break

            chunk_content = text[start:end].strip()
            if chunk_content:
                chunks.append({
                    "content": chunk_content,
                    "chunk_index": chunk_index,
                    "page_number": page_number,
                    "token_count": _estimate_tokens(chunk_content),
                    "metadata": metadata,
                })
                chunk_index += 1

            # Advance with overlap
            start = end - overlap_chars if end < len(text) else len(text)

    return chunks
