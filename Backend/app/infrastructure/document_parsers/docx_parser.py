"""DOCX document parser using python-docx."""

from app.infrastructure.document_parsers.base import DocumentParser


class DOCXParser(DocumentParser):
    def supports(self, file_type: str) -> bool:
        return file_type.lower() == ".docx"

    def parse(self, file_path: str) -> list[dict]:
        from docx import Document

        try:
            doc = Document(file_path)
        except Exception as e:
            raise ValueError(f"Failed to read DOCX: {e}") from e

        # Collect all paragraph text
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)

        # Extract table text
        for table in doc.tables:
            for row in table.rows:
                row_text = "\t".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    paragraphs.append(row_text)

        # DOCX has no fixed pages — group into ~3000-char sections as "pages"
        full_text = "\n".join(paragraphs)
        pages = []
        section_size = 3000
        for i in range(0, max(1, len(full_text)), section_size):
            section = full_text[i:i + section_size]
            if section.strip():
                pages.append({
                    "content": section,
                    "page_number": (i // section_size) + 1,
                    "metadata": {"source": file_path, "format": "docx"},
                })

        return pages if pages else [{"content": "", "page_number": None, "metadata": {"source": file_path}}]
