"""
Feedback Pydantic Schemas

TODO (Milestone 9):
- FeedbackCreateRequest: { message_id: UUID, rating: "up" | "down", comment?: str }
- FeedbackResponse: { id: UUID, message_id: UUID, rating: str, created_at: datetime }
- FeedbackStatsResponse: {
    total_ratings: int,
    thumbs_up: int,
    thumbs_down: int,
    accuracy_rate: float,
    daily_breakdown: list[{ date: str, up: int, down: int, rate: float }],
    weekly_rolling_average: float
  }
- FeedbackListResponse: { items: list[FeedbackDetailResponse], total, page, per_page }
- FeedbackDetailResponse: extends FeedbackResponse + { query_text: str, answer_text: str }
"""
