# RAG Design

## Parsing
- PDF via `PyMuPDF`
- DOCX via `python-docx`
- MD/TXT via UTF-8 text read

## Chunking
- Clean text, heading-aware split, token-window chunking
- Defaults: `chunk_size=700`, `overlap=120`

## Retrieval
- Query rewrite (normalization + term rewrite)
- Vector retrieval (`topK=30`)
- BM25 retrieval (`topK=30`)
- Reciprocal-rank fusion (`topK=20`)
- Lightweight rerank to final `topK=6`

## Generation
- Prompt includes role (onboarding coach), learner state, and cited context.
- Streaming response emits events:
  - `token`
  - `citation`
  - `suggestion`
  - `done`

## Failure behavior
- If retrieval confidence is too low / no chunks are found, the assistant explicitly asks for more policy documents.
