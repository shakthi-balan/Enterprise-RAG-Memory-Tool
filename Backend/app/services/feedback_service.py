"""
Feedback Service

TODO (Milestone 9):
- submit_feedback(message_id, user_id, rating, comment?) -> FeedbackResponse
    - Validate message_id exists
    - Check user hasn't already rated this message (raise 409)
    - Create feedback record
    - Return feedback response

- get_feedback_stats(start_date?, end_date?) -> FeedbackStatsResponse
    - Query feedback within date range
    - Calculate: total, thumbs_up, thumbs_down, accuracy_rate
    - Generate daily breakdown
    - Calculate 7-day rolling average
    - Return stats response

- list_feedback(page, per_page) -> FeedbackListResponse
    - Query feedback with pagination
    - Join with messages to include query/answer text
    - Return paginated list with full context

Dependencies: FeedbackRepository, MessageRepository
"""
