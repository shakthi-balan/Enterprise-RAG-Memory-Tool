"""Excel (XLSX) document parser using openpyxl."""

from app.core.logging import get_logger
from app.infrastructure.document_parsers.base import DocumentParser

logger = get_logger(__name__)


class XLSXParser(DocumentParser):
    def supports(self, file_type: str) -> bool:
        return file_type.lower() in (".xlsx", ".xls")

    def parse(self, file_path: str) -> list[dict]:
        from openpyxl import load_workbook

        try:
            wb = load_workbook(file_path, data_only=True, read_only=True)
        except Exception as e:
            raise ValueError(f"Failed to read Excel file: {e}") from e

        pages = []
        for sheet_idx, sheet_name in enumerate(wb.sheetnames):
            ws = wb[sheet_name]
            rows_text = []
            for row in ws.iter_rows(values_only=True):
                cells = [str(c) if c is not None else "" for c in row]
                row_str = "\t".join(cells).strip()
                if row_str.replace("\t", ""):
                    rows_text.append(row_str)

            content = "\n".join(rows_text)
            if content.strip():
                pages.append({
                    "content": content,
                    "page_number": sheet_idx + 1,
                    "metadata": {"source": file_path, "sheet_name": sheet_name},
                })

        wb.close()
        return pages if pages else [{"content": "", "page_number": None, "metadata": {"source": file_path}}]
