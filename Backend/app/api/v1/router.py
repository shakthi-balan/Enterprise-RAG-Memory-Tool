"""API v1 router — aggregates all endpoint routers and exposes health check."""

import time

from fastapi import APIRouter
from sqlalchemy import text

from app.infrastructure.database import async_session_factory

router = APIRouter()

_start_time = time.time()


# ── Sub-routers (uncomment as milestones are implemented) ──────────────
from app.api.v1.endpoints.auth import router as auth_router

router.include_router(auth_router, prefix="/auth", tags=["Authentication"])

# from app.api.v1.endpoints.auth import router as auth_router  # DONE — Milestone 2
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.query import router as query_router

router.include_router(documents_router, prefix="/documents", tags=["Documents"])
router.include_router(query_router, prefix="/query", tags=["Query"])

# from app.api.v1.endpoints.documents import router as documents_router  # DONE — Milestone 3
# from app.api.v1.endpoints.query import router as query_router  # DONE — Milestone 7
# from app.api.v1.endpoints.conversations import router as conversations_router  # TODO — Milestone 8
# from app.api.v1.endpoints.feedback import router as feedback_router
# from app.api.v1.endpoints.admin import router as admin_router

# router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
# router.include_router(documents_router, prefix="/documents", tags=["Documents"])
# router.include_router(query_router, prefix="/query", tags=["Query"])
# router.include_router(conversations_router, prefix="/conversations", tags=["Conversations"])
# router.include_router(feedback_router, prefix="/feedback", tags=["Feedback"])
# router.include_router(admin_router, prefix="/admin", tags=["Admin"])


@router.get("/health", tags=["System"])
async def health_check():
    """Check status of all system dependencies."""
    checks: dict[str, str] = {}

    # Database
    try:
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        checks["database"] = "connected"
    except Exception:
        checks["database"] = "disconnected"

    # Vector store
    try:
        from app.infrastructure.vector_store.base import get_vector_store

        result = await get_vector_store().health_check()
        checks["vector_store"] = result.get("status", "disconnected")
    except Exception:
        checks["vector_store"] = "disconnected"

    # Graph DB
    try:
        from app.infrastructure.graph.base import get_graph_store

        result = await get_graph_store().health_check()
        checks["graph_db"] = result.get("status", "disconnected")
    except Exception:
        checks["graph_db"] = "disconnected"

    all_connected = checks["database"] == "connected"
    status = "healthy" if all_connected else "degraded"

    return {
        "status": status,
        "uptime_seconds": int(time.time() - _start_time),
        "components": checks,
    }
