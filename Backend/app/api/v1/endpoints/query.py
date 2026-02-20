"""Query endpoints — Milestone 7.

POST /   — RAG query, returns structured answer with citations.
POST /stream — Same pipeline, streams the answer as Server-Sent Events.
"""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.query import QueryRequest, QueryResponse
from app.services.query_service import QueryService

router = APIRouter()


@router.post("", response_model=QueryResponse)
async def query(
    body: QueryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit a question and receive an answer with citations.

    Runs the full RAG pipeline: embed → vector search → graph traversal →
    LLM completion → citations → confidence score.
    """
    service = QueryService(db)
    return await service.execute(
        question=body.question,
        user_id=current_user.id,
        conversation_id=body.conversation_id,
    )


@router.post("/stream")
async def query_stream(
    body: QueryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit a question and receive a streamed Server-Sent Events response.

    Event types:
      {"type": "token",    "data": "<partial answer text>"}
      {"type": "citation", "data": "<JSON-serialised Citation>"}
      {"type": "done",     "data": ""}
      {"type": "error",    "data": "<error message>"}
    """
    service = QueryService(db)

    async def event_generator():
        async for chunk in service.stream(
            question=body.question,
            user_id=current_user.id,
            conversation_id=body.conversation_id,
        ):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
