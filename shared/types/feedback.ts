/** Feedback types — mirrors backend Pydantic schemas. */

export type Rating = "up" | "down";

export interface FeedbackCreateRequest {
  message_id: string;
  rating: Rating;
  comment?: string;
}

export interface FeedbackResponse {
  id: string;
  message_id: string;
  rating: Rating;
  created_at: string;
}

export interface DailyBreakdown {
  date: string;
  up: number;
  down: number;
  rate: number;
}

export interface FeedbackStatsResponse {
  total_ratings: number;
  thumbs_up: number;
  thumbs_down: number;
  accuracy_rate: number;
  daily_breakdown: DailyBreakdown[];
  weekly_rolling_average: number;
}
