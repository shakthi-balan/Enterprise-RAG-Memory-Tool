"""
Feedback Repository

Data access layer for Feedback model.

TODO (Milestone 9):
- create_feedback(message_id, user_id, rating, comment?) -> Feedback
- get_feedback_by_message(message_id) -> Feedback | None
- get_feedback_by_user_and_message(user_id, message_id) -> Feedback | None
- list_feedback(page, per_page) -> tuple[list[Feedback], int]
- get_stats(start_date?, end_date?) -> dict
    - { total, thumbs_up, thumbs_down, daily_breakdown }
- get_feedback_with_context(page, per_page) -> list[dict]
    - Join feedback with message content for admin review

All methods receive an AsyncSession via dependency injection.
"""
