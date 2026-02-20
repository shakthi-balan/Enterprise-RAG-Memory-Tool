"""
Feedback Model

TODO (Milestone 9):
- SQLAlchemy model for feedback table
- Fields:
    - id: UUID, primary key
    - message_id: UUID, FK to messages.id, unique (one rating per message)
    - user_id: UUID, FK to users.id
    - rating: str (up, down)
    - comment: text, nullable
    - created_at: datetime
- Relationships:
    - message: one-to-one
    - user: many-to-one
- Indexes:
    - (user_id, created_at) for per-user feedback queries
    - (created_at) for date-range analytics
"""
