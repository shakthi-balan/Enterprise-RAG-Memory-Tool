"""
SQLAlchemy ORM Models

All models use SQLAlchemy declarative base.
Import all models here so Alembic can detect them for migrations.
"""

from app.models.user import User  # noqa: F401
from app.models.document import Document, Chunk  # noqa: F401
# TODO (Milestone 8):    from app.models.conversation import Conversation, Message
# TODO (Milestone 9):    from app.models.feedback import Feedback
