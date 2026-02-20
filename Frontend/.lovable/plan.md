
# Enterprise AI Memory Tool — Frontend

A clean, minimalistic frontend for your FastAPI-powered RAG (Retrieval Augmented Generation) backend. Modern dark/light theme with a professional, uncluttered feel.

---

## 1. Configuration & API Layer
- Configurable API base URL (defaulting to `http://localhost:8000`)
- API service layer with JWT token management (stored in memory/localStorage)
- Axios/fetch wrapper with auth headers and error handling

## 2. Authentication Pages

### Login Page
- Minimal centered card with email + password inputs
- "Sign in" button, link to register

### Register Page
- Email, password, role selection (user/admin)
- Auto-redirect to login on success

### Auth State
- Protected routes that redirect to login when unauthenticated
- User profile accessible from a subtle header avatar/menu

## 3. Main Layout
- Clean top navigation bar with: app name, navigation links, user menu (profile info + logout)
- Sidebar-free design to keep it minimal
- Responsive for desktop and tablet

## 4. Dashboard / Home
- System health status indicator (green/yellow/red dot) from `/health`
- Quick stats: total documents, system status
- Quick-access buttons to "Upload Document" and "Ask a Question"

## 5. Documents Section

### Document List Page
- Clean table/list view with document name, status, file type, upload date
- Status badges (uploaded → processing → processed → failed)
- Filter by status and file type
- Pagination controls
- Click a document to see details

### Document Detail Page
- Document metadata (filename, size, type, dates)
- Processing status with progress indicator (chunks processed / total)
- Embedding status (pending/in-progress/completed)
- Entities list (if available) — shown as tags/chips
- Relationships list — shown as a simple source → relationship → target table
- Delete button (admin only)

### Upload Dialog
- Drag-and-drop or click-to-upload area
- Multi-file support
- Shows upload progress and then redirects to document list

## 6. Query / Chat Interface
- The star of the app — a clean, centered chat-like interface
- Text input at the bottom: "Ask a question about your documents..."
- Streaming support using SSE (`/query/stream`) — tokens appear word by word
- Each answer displays:
  - The AI-generated response
  - Citations shown as collapsible cards below the answer (document name, page, excerpt, relevance score)
  - Confidence badge (high/medium/low)
- Previous queries shown in a scrollable conversation-style layout (client-side only, no persistence)

## 7. Design System
- Minimalistic with generous whitespace
- Light mode by default with dark mode toggle
- Subtle accent color (blue or indigo)
- Clean typography, consistent spacing
- Smooth transitions and loading states (skeleton loaders)

