# API Contract (`/api/v1`)

## Auth
- `POST /auth/login`
- `GET /me`

## Documents
- `POST /documents/upload`
- `GET /documents`
- `POST /documents/{id}/ingest`
- `GET /documents/{id}/status`

## RAG Chat
- `POST /rag/chat/stream` (SSE)

## Plans
- `POST /plans/generate`
- `GET /plans`
- `PUT /plans/{id}`
- `POST /plans/{id}/publish`

## Learner
- `GET /learner/plan`

## Assessment / Assignment
- `POST /assessments/{id}/submit`
- `POST /assignments/{id}/submit`

## Admin Reports
- `GET /admin/reports/progress`
