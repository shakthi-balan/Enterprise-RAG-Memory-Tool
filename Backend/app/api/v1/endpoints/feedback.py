"""
Feedback Endpoints

TODO (Milestone 9):
- POST /
    - Protected route
    - Request: { message_id: str, rating: "up" | "down", comment?: str }
    - Store feedback linked to message, user, query, and conversation
    - Return: { id, message_id, rating, created_at }
    - Error: 400 if message_id invalid, 409 if already rated

- GET /stats
    - Protected route (admin only)
    - Return: {
        total_ratings: int,
        thumbs_up: int,
        thumbs_down: int,
        accuracy_rate: float (thumbs_up / total),
        daily_breakdown: [{ date, up, down, rate }],
        weekly_rolling_average: float
      }
    - Optional query params: start_date, end_date

- GET /
    - Protected route (admin only)
    - List all feedback with pagination
    - Include associated query text and answer for context
    - Return: { items: [...], total, page, per_page }
"""
