/** Document types — mirrors backend Pydantic schemas. */

export type DocumentStatus = "uploaded" | "processing" | "indexed" | "failed";
export type FileType = ".pdf" | ".docx" | ".txt" | ".xlsx" | ".xls" | ".pptx";

export interface DocumentResponse {
  id: string;
  filename: string;
  file_type: FileType;
  file_size: number;
  status: DocumentStatus;
  uploaded_by: string;
  created_at: string;
}

export interface DocumentDetailResponse extends DocumentResponse {
  chunk_count: number;
  embedding_status: string;
  graph_status: string;
}

export interface DocumentStatusResponse {
  status: DocumentStatus;
  chunks_processed: number;
  chunks_total: number;
  embeddings_done: boolean;
  graph_done: boolean;
}
