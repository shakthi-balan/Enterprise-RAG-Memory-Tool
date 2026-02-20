"""Plain text document parser."""

from app.infrastructure.document_parsers.base import DocumentParser


class TXTParser(DocumentParser):
    def supports(self, file_type: str) -> bool:
        return file_type.lower() == ".txt"

    def parse(self, file_path: str) -> list[dict]:
        # Try UTF-8 first, fall back to latin-1
        for encoding in ("utf-8", "latin-1"):
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    text = f.read()
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError(f"Unable to decode text file: {file_path}")

        # Split into sections by double newlines, or return as single page
        sections = [s.strip() for s in text.split("\n\n") if s.strip()]
        if not sections:
            return [{"content": "", "page_number": None, "metadata": {"source": file_path}}]

        # Group small sections together (target ~3000 chars per "page")
        pages = []
        current = ""
        page_num = 1
        for section in sections:
            if len(current) + len(section) > 3000 and current:
                pages.append({
                    "content": current,
                    "page_number": page_num,
                    "metadata": {"source": file_path},
                })
                page_num += 1
                current = section
            else:
                current = f"{current}\n\n{section}" if current else section

        if current:
            pages.append({
                "content": current,
                "page_number": page_num,
                "metadata": {"source": file_path},
            })

        return pages
