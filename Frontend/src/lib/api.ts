import axios from "axios";

const API_BASE_URL = localStorage.getItem("api_base_url") || "http://localhost:8000";

export const api = axios.create({
  baseURL: API_BASE_URL,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("auth_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("auth_token");
      localStorage.removeItem("user");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export function setBaseUrl(url: string) {
  localStorage.setItem("api_base_url", url);
  api.defaults.baseURL = url;
}

export function getBaseUrl() {
  return api.defaults.baseURL || API_BASE_URL;
}

// Auth
export const authApi = {
  login: (email: string, password: string) =>
    api.post("/api/v1/auth/login", { email, password }),
  register: (email: string, password: string, role: string) =>
    api.post("/api/v1/auth/register", { email, password, role }),
  me: () => api.get("/api/v1/auth/me"),
};

// Health
export const healthApi = {
  check: () => api.get("/api/v1/health"),
};

// Documents
export const documentsApi = {
  list: (params?: { skip?: number; limit?: number; status?: string; file_type?: string }) =>
    api.get("/api/v1/documents", { params }),
  get: (id: string) => api.get(`/api/v1/documents/${id}`),
  getStatus: (id: string) => api.get(`/api/v1/documents/${id}/status`),
  getEmbeddingsStatus: (id: string) => api.get(`/api/v1/documents/${id}/embeddings/status`),
  getEntities: (id: string) => api.get(`/api/v1/documents/${id}/entities`),
  getRelationships: (id: string) => api.get(`/api/v1/documents/${id}/relationships`),
  upload: (files: File[]) => {
    const formData = new FormData();
    files.forEach((f) => formData.append("files", f));
    return api.post("/api/v1/documents/upload", formData);
  },
  delete: (id: string) => api.delete(`/api/v1/documents/${id}`),
};

// Query
export const queryApi = {
  query: (question: string, options?: { use_graph?: boolean; top_k?: number }) =>
    api.post("/api/v1/query", { question, ...options }),
  stream: (question: string, options?: { use_graph?: boolean; top_k?: number }) => {
    const token = localStorage.getItem("auth_token");
    const baseUrl = api.defaults.baseURL;
    return fetch(`${baseUrl}/api/v1/query/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ question, ...options }),
    });
  },
};
