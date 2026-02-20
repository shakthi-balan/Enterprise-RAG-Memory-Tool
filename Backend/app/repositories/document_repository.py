"""Document repository — data access layer for Document and Chunk models."""

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Chunk, Document


class DocumentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        filename: str,
        original_filename: str,
        file_type: str,
        file_size: int,
        file_path: str,
        uploaded_by: str,
    ) -> Document:
        doc = Document(
            filename=filename,
            original_filename=original_filename,
            file_type=file_type,
            file_size=file_size,
            file_path=file_path,
            uploaded_by=uploaded_by,
        )
        self.session.add(doc)
        await self.session.flush()
        return doc

    async def get_by_id(self, document_id: str) -> Document | None:
        result = await self.session.execute(
            select(Document).where(Document.id == document_id)
        )
        return result.scalar_one_or_none()

    async def list_documents(
        self,
        page: int = 1,
        per_page: int = 20,
        status: str | None = None,
        file_type: str | None = None,
    ) -> tuple[list[Document], int]:
        query = select(Document)
        count_query = select(func.count()).select_from(Document)

        if status:
            query = query.where(Document.status == status)
            count_query = count_query.where(Document.status == status)
        if file_type:
            query = query.where(Document.file_type == file_type)
            count_query = count_query.where(Document.file_type == file_type)

        # Total count
        total = (await self.session.execute(count_query)).scalar_one()

        # Paginated results
        offset = (page - 1) * per_page
        result = await self.session.execute(
            query.order_by(Document.created_at.desc()).offset(offset).limit(per_page)
        )
        documents = list(result.scalars().all())
        return documents, total

    async def update_status(
        self, document_id: str, status: str, error_message: str | None = None
    ) -> Document | None:
        doc = await self.get_by_id(document_id)
        if not doc:
            return None
        doc.status = status
        if error_message is not None:
            doc.error_message = error_message
        await self.session.flush()
        return doc

    async def delete(self, document_id: str) -> bool:
        doc = await self.get_by_id(document_id)
        if not doc:
            return False
        await self.session.delete(doc)
        await self.session.flush()
        return True

    async def get_stats(self) -> dict:
        total = (
            await self.session.execute(select(func.count()).select_from(Document))
        ).scalar_one()

        total_size = (
            await self.session.execute(select(func.coalesce(func.sum(Document.file_size), 0)))
        ).scalar_one()

        # Count by status
        status_rows = await self.session.execute(
            select(Document.status, func.count())
            .group_by(Document.status)
        )
        by_status = {row[0]: row[1] for row in status_rows.all()}

        return {
            "total_documents": total,
            "total_size_bytes": total_size,
            "documents_by_status": by_status,
        }

    # ── Chunk methods (Milestone 4) ────────────────────────────────────

    async def create_chunks(self, document_id: str, chunks: list[dict]) -> list[Chunk]:
        """Bulk-insert parsed chunks for a document."""
        db_chunks = [
            Chunk(
                document_id=document_id,
                content=c["content"],
                chunk_index=c["chunk_index"],
                page_number=c.get("page_number"),
                token_count=c.get("token_count", 0),
                chunk_metadata=c.get("metadata"),
            )
            for c in chunks
        ]
        self.session.add_all(db_chunks)
        await self.session.flush()
        return db_chunks

    async def get_chunks_by_document(self, document_id: str) -> list[Chunk]:
        result = await self.session.execute(
            select(Chunk)
            .where(Chunk.document_id == document_id)
            .order_by(Chunk.chunk_index)
        )
        return list(result.scalars().all())

    async def count_chunks(self, document_id: str) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Chunk).where(Chunk.document_id == document_id)
        )
        return result.scalar_one()

    async def count_chunks_by_embedding_status(self, document_id: str) -> dict:
        rows = await self.session.execute(
            select(Chunk.embedding_status, func.count())
            .where(Chunk.document_id == document_id)
            .group_by(Chunk.embedding_status)
        )
        return {row[0]: row[1] for row in rows.all()}

    async def delete_chunks_by_document(self, document_id: str) -> None:
        await self.session.execute(delete(Chunk).where(Chunk.document_id == document_id))
        await self.session.flush()

    async def update_chunks_embedding_status(
        self, chunk_ids: list[str], status: str
    ) -> None:
        """Bulk-update embedding_status for a list of chunk IDs."""
        if not chunk_ids:
            return
        await self.session.execute(
            update(Chunk)
            .where(Chunk.id.in_(chunk_ids))
            .values(embedding_status=status)
        )
        await self.session.flush()

    # TODO (Milestone 4 - additional chunk methods):
    # async def get_chunk(chunk_id) -> Chunk | None
