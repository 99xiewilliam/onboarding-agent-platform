import os
import shutil
import time
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Document, DocumentChunk, DocumentStatus, Skill, User
from app.services.rag.code_chunker import CodeChunker
from app.services.rag.code_extractor import CodeExtractor
from app.db.session import SessionLocal
from app.services.rag.chunker import Chunker
from app.services.rag.document_parser import DocumentParser
from app.services.rag.embedding_client import EmbeddingClient


class DocumentService:
    allowed_ext = {".pdf", ".docx", ".md", ".txt"}

    def __init__(self) -> None:
        self.settings = get_settings()
        self.embedding_client = EmbeddingClient()
        self.code_chunker = CodeChunker()

    def upload(self, db: Session, file: UploadFile, user: User) -> Document:
        suffix = Path(file.filename).suffix.lower()
        if suffix not in self.allowed_ext:
            raise HTTPException(status_code=400, detail="Unsupported file type")

        upload_dir = Path(self.settings.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)

        safe_name = f"{user.id}_{time.time_ns()}_{file.filename}"
        dest = upload_dir / safe_name
        with dest.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        doc = Document(
            organization_id=user.organization_id,
            uploaded_by=user.id,
            file_name=file.filename,
            file_path=str(dest),
            file_type=suffix,
            file_size=dest.stat().st_size,
            ingest_status=DocumentStatus.UPLOADED.value,
            ingest_cancel_requested=False,
            is_deleted=False,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        return doc

    def list_documents(self, db: Session, organization_id: int) -> list[Document]:
        return (
            db.query(Document)
            .filter(Document.organization_id == organization_id, Document.is_deleted.is_(False))
            .order_by(Document.created_at.desc())
            .all()
        )

    def list_trash(self, db: Session, organization_id: int) -> list[Document]:
        return (
            db.query(Document)
            .filter(Document.organization_id == organization_id, Document.is_deleted.is_(True))
            .order_by(Document.deleted_at.desc(), Document.created_at.desc())
            .all()
        )

    def get_status(self, db: Session, organization_id: int, document_id: int) -> Document:
        doc = (
            db.query(Document)
            .filter(Document.organization_id == organization_id, Document.id == document_id, Document.is_deleted.is_(False))
            .first()
        )
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        return doc

    def soft_delete(self, db: Session, organization_id: int, document_id: int, deleted_by: int) -> bool:
        doc = (
            db.query(Document)
            .filter(Document.organization_id == organization_id, Document.id == document_id)
            .first()
        )
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        if doc.is_deleted:
            return False

        doc.ingest_cancel_requested = True
        if doc.ingest_status == DocumentStatus.INGESTING.value:
            doc.ingest_status = DocumentStatus.CANCELLED.value
            doc.ingest_error = "Cancelled by admin"
        doc.is_deleted = True
        doc.deleted_at = datetime.utcnow()
        doc.deleted_by = deleted_by

        db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
        db.query(Skill).filter(Skill.source_document_id == doc.id).delete()
        db.commit()
        return True

    def restore(self, db: Session, organization_id: int, document_id: int) -> Document:
        doc = (
            db.query(Document)
            .filter(Document.organization_id == organization_id, Document.id == document_id, Document.is_deleted.is_(True))
            .first()
        )
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        doc.is_deleted = False
        doc.deleted_at = None
        doc.deleted_by = None
        doc.delete_reason = None
        doc.ingest_cancel_requested = False
        doc.ingest_status = DocumentStatus.UPLOADED.value
        doc.ingest_error = None
        db.commit()
        db.refresh(doc)
        return doc

    def purge(self, db: Session, organization_id: int, document_id: int) -> bool:
        doc = (
            db.query(Document)
            .filter(Document.organization_id == organization_id, Document.id == document_id, Document.is_deleted.is_(True))
            .first()
        )
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
        db.query(Skill).filter(Skill.source_document_id == doc.id).delete()

        path = Path(doc.file_path)
        try:
            if path.exists():
                path.unlink()
        except Exception:
            # Keep DB cleanup successful even if local file is already gone.
            pass

        db.delete(doc)
        db.commit()
        return True

    def ingest_document(self, document_id: int) -> None:
        db = SessionLocal()
        try:
            doc = db.query(Document).filter(Document.id == document_id).first()
            if not doc:
                return

            if doc.is_deleted:
                return

            doc.ingest_status = DocumentStatus.INGESTING.value
            doc.ingest_error = None
            doc.ingest_cancel_requested = False
            db.commit()

            if self._cancel_requested(db, document_id):
                return

            raw_text = DocumentParser.parse(doc.file_path)
            if not raw_text.strip():
                raise ValueError("Empty document content")

            if self._cancel_requested(db, document_id):
                return

            chunks = Chunker.to_chunks(
                raw_text,
                chunk_size=self.settings.rag_chunk_size,
                chunk_overlap=self.settings.rag_chunk_overlap,
            )
            code_segments = CodeExtractor.extract(raw_text)
            code_chunks = self.code_chunker.chunk_segments(code_segments)

            text_payloads = [
                {
                    "text": chunk.text,
                    "title": chunk.title,
                    "source_page": chunk.source_page,
                    "chunk_type": "text",
                    "language": "unknown",
                    "symbol_name": None,
                    "symbol_kind": None,
                    "start_line": None,
                    "end_line": None,
                    "source_section": chunk.title,
                    "index_version": "v1_text",
                }
                for chunk in chunks
            ]

            code_payloads = [
                {
                    "text": chunk.text,
                    "title": chunk.source_section or chunk.symbol_name or "code",
                    "source_page": chunk.source_page,
                    "chunk_type": "code",
                    "language": chunk.language,
                    "symbol_name": chunk.symbol_name,
                    "symbol_kind": chunk.symbol_kind,
                    "start_line": chunk.start_line,
                    "end_line": chunk.end_line,
                    "source_section": chunk.source_section,
                    "index_version": "v2_code_aware",
                }
                for chunk in code_chunks
                if chunk.text.strip()
            ]

            all_payloads = text_payloads + code_payloads
            texts = [item["text"] for item in all_payloads]
            if not texts:
                raise ValueError("No chunkable content")
            vectors = self.embedding_client.embed_texts(texts)

            if self._cancel_requested(db, document_id):
                return

            db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()

            for idx, (chunk, vector) in enumerate(zip(all_payloads, vectors)):
                db.add(
                    DocumentChunk(
                        organization_id=doc.organization_id,
                        document_id=doc.id,
                        chunk_index=idx,
                        text=chunk["text"],
                        token_count=len(chunk["text"].split()),
                        source_page=chunk["source_page"],
                        title=chunk["title"],
                        chunk_metadata={
                            "file_name": doc.file_name,
                            "chunk_type": chunk["chunk_type"],
                            "language": chunk["language"],
                            "symbol_name": chunk["symbol_name"],
                            "symbol_kind": chunk["symbol_kind"],
                            "start_line": chunk["start_line"],
                            "end_line": chunk["end_line"],
                            "source_section": chunk["source_section"],
                            "index_version": chunk["index_version"],
                        },
                        embedding=vector,
                    )
                )

            self._extract_skills(db, doc, chunks)

            refreshed = db.query(Document).filter(Document.id == doc.id).first()
            if refreshed and refreshed.ingest_cancel_requested:
                self._mark_cancelled(db, refreshed)
                return

            doc.ingest_status = DocumentStatus.INGESTED.value
            doc.ingest_cancel_requested = False
            db.commit()
        except Exception as exc:
            db.rollback()
            doc = db.query(Document).filter(Document.id == document_id).first()
            if doc:
                if doc.ingest_cancel_requested:
                    doc.ingest_status = DocumentStatus.CANCELLED.value
                    doc.ingest_error = "Cancelled by admin"
                else:
                    doc.ingest_status = DocumentStatus.FAILED.value
                    doc.ingest_error = str(exc)
                db.commit()
        finally:
            db.close()

    def _extract_skills(self, db: Session, doc: Document, chunks) -> None:
        db.query(Skill).filter(Skill.source_document_id == doc.id).delete()
        seen = set()
        candidates = []
        for chunk in chunks:
            if chunk.title and 2 <= len(chunk.title) <= 60:
                candidates.append(chunk.title)

        if not candidates:
            candidates = ["代码规范", "业务流程", "沟通协作"]

        for title in candidates[:10]:
            skill_name = title.strip()
            if skill_name in seen:
                continue
            seen.add(skill_name)
            db.add(
                Skill(
                    organization_id=doc.organization_id,
                    name=skill_name,
                    description=f"来源于 {doc.file_name}",
                    source_document_id=doc.id,
                )
            )

    def _mark_cancelled(self, db: Session, doc: Document) -> None:
        db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
        db.query(Skill).filter(Skill.source_document_id == doc.id).delete()
        doc.ingest_status = DocumentStatus.CANCELLED.value
        doc.ingest_error = "Cancelled by admin"
        db.commit()

    def _cancel_requested(self, db: Session, document_id: int) -> bool:
        current = db.query(Document).filter(Document.id == document_id).first()
        if not current:
            return True
        if current.ingest_cancel_requested:
            self._mark_cancelled(db, current)
            return True
        return False
