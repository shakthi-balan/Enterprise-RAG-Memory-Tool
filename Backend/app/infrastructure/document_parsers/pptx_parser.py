"""PowerPoint (PPTX) document parser using python-pptx."""

from app.infrastructure.document_parsers.base import DocumentParser


class PPTXParser(DocumentParser):
    def supports(self, file_type: str) -> bool:
        return file_type.lower() == ".pptx"

    def parse(self, file_path: str) -> list[dict]:
        from pptx import Presentation

        try:
            prs = Presentation(file_path)
        except Exception as e:
            raise ValueError(f"Failed to read PowerPoint file: {e}") from e

        pages = []
        for slide_idx, slide in enumerate(prs.slides):
            parts = []
            title = ""

            for shape in slide.shapes:
                if shape.has_text_frame:
                    text = shape.text_frame.text.strip()
                    if text:
                        # First title placeholder becomes slide title
                        if shape.shape_type is not None and hasattr(shape, "placeholder_format"):
                            if shape.placeholder_format is not None and shape.placeholder_format.idx == 0:
                                title = text
                        parts.append(text)

                if shape.has_table:
                    for row in shape.table.rows:
                        row_text = "\t".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                        if row_text:
                            parts.append(row_text)

            # Include speaker notes
            notes_text = ""
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                notes_text = slide.notes_slide.notes_text_frame.text.strip()
                if notes_text:
                    parts.append(f"[Speaker Notes] {notes_text}")

            content = "\n".join(parts)
            if content.strip():
                pages.append({
                    "content": content,
                    "page_number": slide_idx + 1,
                    "metadata": {
                        "source": file_path,
                        "slide_title": title,
                        "has_notes": bool(notes_text),
                    },
                })

        return pages if pages else [{"content": "", "page_number": None, "metadata": {"source": file_path}}]
