/** Shared API types — pagination, errors, health. */

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
}

export interface ErrorResponse {
  detail: string;
}

export interface HealthCheckResponse {
  status: "healthy" | "degraded" | "unhealthy";
  uptime_seconds: number;
  components: {
    database: string;
    vector_store: string;
    graph_db: string;
  };
}
