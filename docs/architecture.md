# Architecture

## Runtime components
- Frontend: Next.js App Router, `next-intl`, React Query, Zustand.
- Backend: FastAPI with layered modules (`routers/services/rag/db`).
- Storage: SQLAlchemy models prepared for Postgres schema; local default uses SQLite for fast boot.
- Embedding/LLM: OpenAI-compatible endpoints with local fallback.

## Request flow
1. Admin uploads policy documents.
2. Ingest task parses file, cleans text, chunks text, stores embeddings and chunk metadata.
3. Learner sends chat question.
4. Backend performs query rewrite -> hybrid retrieval -> rerank -> prompt assembly.
5. Model answer streams via SSE with citations and next-step suggestion.
6. Progress events are recorded for report metrics.

## Role model
- `admin`: document ingest, plan generate/edit/publish, report access.
- `learner`: chat learning, plan view, assessment and assignment submission.
