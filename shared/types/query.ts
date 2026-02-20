/** Query types — mirrors backend Pydantic schemas. */

export type Confidence = "high" | "medium" | "low";

export interface QueryRequest {
  question: string;
  conversation_id?: string;
}

export interface Citation {
  document_name: string;
  page: number | null;
  excerpt: string;
  relevance_score: number;
}

export interface QueryResponse {
  answer: string;
  citations: Citation[];
  confidence: Confidence;
  conversation_id: string;
  message_id: string;
}

export interface ConversationSummary {
  id: string;
  preview: string;
  message_count: number;
  created_at: string;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  confidence?: Confidence;
  created_at: string;
}

export interface ConversationDetail {
  id: string;
  messages: Message[];
  created_at: string;
}
