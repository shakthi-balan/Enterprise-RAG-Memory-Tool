"""
Rate Limiting

TODO (Milestone 10):
- Configure slowapi rate limiter with in-memory or Redis backend
- Default: RATE_LIMIT_PER_HOUR queries per user (from config)
- Key function: extract user_id from JWT token for per-user limiting
- Custom 429 response with friendly message and reset time:
    "You've used N queries this hour. Next reset at HH:MM."
- Progressive warning headers at 80% usage
- Admin override: admin users bypass rate limits
- Admin endpoint to configure rate limits dynamically
"""
