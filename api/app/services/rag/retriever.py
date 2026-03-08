import math
import re
from collections import defaultdict
from dataclasses import dataclass
from typing import List

import numpy as np
from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Document, DocumentChunk


@dataclass
class RetrievedChunk:
    chunk_id: int
    document_id: int
    file_name: str
    text: str
    score: float
    source_page: int | None
    title: str | None
    chunk_type: str | None
    language: str | None
    symbol_name: str | None
    symbol_kind: str | None
    start_line: int | None
    end_line: int | None


class HybridRetriever:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _tokenize(self, text: str) -> list[str]:
        return [tok for tok in re.split(r"\W+", text.lower()) if tok]

    def _cosine(self, a: list[float], b: list[float]) -> float:
        vector_a = np.array(a, dtype=float)
        vector_b = np.array(b, dtype=float)
        if vector_a.shape != vector_b.shape:
            n = min(len(vector_a), len(vector_b))
            vector_a = vector_a[:n]
            vector_b = vector_b[:n]
        denom = np.linalg.norm(vector_a) * np.linalg.norm(vector_b)
        if denom == 0:
            return 0.0
        return float(np.dot(vector_a, vector_b) / denom)

    def _is_code_query(self, query: str) -> bool:
        q = query.lower()
        signals = [
            "代码",
            "函数",
            "方法",
            "类",
            "接口",
            "实现",
            "示例",
            "python",
            "javascript",
            "typescript",
            "function",
            "class",
            "api",
            "code",
        ]
        return any(token in q for token in signals)

    def _pick_version(self, metadata: dict | None) -> bool:
        active = (self.settings.rag_index_version_active or "hybrid").lower()
        if active == "hybrid":
            return True
        if not metadata:
            return active == "v1_text"
        return str(metadata.get("index_version", "")).lower() == active

    def retrieve(self, db: Session, query: str, query_embedding: list[float], vector_top_k: int = 30, bm25_top_k: int = 30, fused_top_k: int = 20, rerank_top_k: int = 6) -> List[RetrievedChunk]:
        chunks = (
            db.query(DocumentChunk, Document)
            .join(Document, DocumentChunk.document_id == Document.id)
            .filter(Document.ingest_status == "ingested", Document.is_deleted.is_(False))
            .all()
        )
        chunks = [(chunk, doc) for chunk, doc in chunks if self._pick_version(chunk.chunk_metadata)]
        if not chunks:
            return []

        code_query = self._is_code_query(query)

        vector_rank = []
        for chunk, doc in chunks:
            if chunk.embedding is None:
                continue
            score = self._cosine(query_embedding, list(chunk.embedding))
            vector_rank.append((chunk, doc, score))
        vector_rank.sort(key=lambda x: x[2], reverse=True)
        vector_rank = vector_rank[:vector_top_k]

        tokenized_corpus = [self._tokenize(chunk.text) for chunk, _doc in chunks]
        bm25 = BM25Okapi(tokenized_corpus)
        bm25_scores = bm25.get_scores(self._tokenize(query))
        indexed = list(enumerate(bm25_scores))
        indexed.sort(key=lambda x: x[1], reverse=True)
        bm25_rank = [(chunks[i][0], chunks[i][1], score) for i, score in indexed[:bm25_top_k]]

        fused = defaultdict(float)
        chunk_doc_map = {}

        for rank, (chunk, doc, _score) in enumerate(vector_rank, start=1):
            fused[chunk.id] += 1.0 / (60 + rank)
            chunk_doc_map[chunk.id] = (chunk, doc)

        for rank, (chunk, doc, _score) in enumerate(bm25_rank, start=1):
            fused[chunk.id] += 1.0 / (60 + rank)
            chunk_doc_map[chunk.id] = (chunk, doc)

        fused_ids = sorted(fused.items(), key=lambda x: x[1], reverse=True)[:fused_top_k]
        query_tokens = set(self._tokenize(query))

        reranked = []
        for chunk_id, fused_score in fused_ids:
            chunk, doc = chunk_doc_map[chunk_id]
            chunk_tokens = set(self._tokenize(chunk.text))
            overlap = len(query_tokens & chunk_tokens)
            metadata = chunk.chunk_metadata or {}
            chunk_type = str(metadata.get("chunk_type", "text"))
            symbol_name = metadata.get("symbol_name")
            chunk_language = metadata.get("language")
            symbol_kind = metadata.get("symbol_kind")
            start_line = metadata.get("start_line")
            end_line = metadata.get("end_line")

            rerank_score = fused_score + 0.01 * overlap + 0.001 * math.log1p(len(chunk.text))
            if code_query and chunk_type == "code":
                rerank_score += 0.08
                if symbol_name and symbol_name.lower() in query.lower():
                    rerank_score += 0.08
            if not code_query and chunk_type != "code":
                rerank_score += 0.04
            reranked.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=doc.id,
                    file_name=doc.file_name,
                    text=chunk.text,
                    score=rerank_score,
                    source_page=chunk.source_page,
                    title=chunk.title,
                    chunk_type=chunk_type,
                    language=chunk_language,
                    symbol_name=symbol_name,
                    symbol_kind=symbol_kind,
                    start_line=start_line,
                    end_line=end_line,
                )
            )

        reranked.sort(key=lambda x: x.score, reverse=True)
        return reranked[:rerank_top_k]
