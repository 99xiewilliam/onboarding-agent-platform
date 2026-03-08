from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.base import Base
from app.db.seed import seed_default_users
from app.db.session import SessionLocal, engine


settings = get_settings()
setup_logging()

app = FastAPI(title=settings.app_name)
app.include_router(api_router, prefix=settings.api_prefix)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def ensure_sqlite_document_columns() -> None:
    if not settings.database_url.startswith("sqlite"):
        return

    with engine.begin() as conn:
        table_exists = conn.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='documents'")
        ).first()
        if not table_exists:
            return

        columns = {row[1] for row in conn.execute(text("PRAGMA table_info(documents)")).fetchall()}
        alter_statements = []
        if "ingest_cancel_requested" not in columns:
            alter_statements.append(
                "ALTER TABLE documents ADD COLUMN ingest_cancel_requested INTEGER NOT NULL DEFAULT 0"
            )
        if "is_deleted" not in columns:
            alter_statements.append("ALTER TABLE documents ADD COLUMN is_deleted INTEGER NOT NULL DEFAULT 0")
        if "deleted_at" not in columns:
            alter_statements.append("ALTER TABLE documents ADD COLUMN deleted_at DATETIME")
        if "deleted_by" not in columns:
            alter_statements.append("ALTER TABLE documents ADD COLUMN deleted_by INTEGER")
        if "delete_reason" not in columns:
            alter_statements.append("ALTER TABLE documents ADD COLUMN delete_reason TEXT")

        for stmt in alter_statements:
            conn.execute(text(stmt))

        indexes = {row[1] for row in conn.execute(text("PRAGMA index_list(documents)")).fetchall()}
        if "ix_documents_is_deleted" not in indexes:
            conn.execute(text("CREATE INDEX ix_documents_is_deleted ON documents (is_deleted)"))


def ensure_sqlite_plan_columns() -> None:
    if not settings.database_url.startswith("sqlite"):
        return

    with engine.begin() as conn:
        plan_exists = conn.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='learning_plans'")
        ).first()
        task_exists = conn.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='learning_tasks'")
        ).first()

        if plan_exists:
            plan_columns = {row[1] for row in conn.execute(text("PRAGMA table_info(learning_plans)")).fetchall()}
            if "generation_mode" not in plan_columns:
                conn.execute(
                    text(
                        "ALTER TABLE learning_plans ADD COLUMN generation_mode TEXT NOT NULL DEFAULT 'manual'"
                    )
                )
            if "review_status" not in plan_columns:
                conn.execute(
                    text(
                        "ALTER TABLE learning_plans ADD COLUMN review_status TEXT NOT NULL DEFAULT 'approved'"
                    )
                )
            if "quality_report" not in plan_columns:
                conn.execute(
                    text("ALTER TABLE learning_plans ADD COLUMN quality_report JSON NOT NULL DEFAULT '{}'")
                )

        if task_exists:
            task_columns = {row[1] for row in conn.execute(text("PRAGMA table_info(learning_tasks)")).fetchall()}
            if "task_metadata" not in task_columns:
                conn.execute(
                    text("ALTER TABLE learning_tasks ADD COLUMN task_metadata JSON NOT NULL DEFAULT '{}'")
                )


@app.on_event("startup")
def startup_event() -> None:
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_document_columns()
    ensure_sqlite_plan_columns()
    db = SessionLocal()
    try:
        seed_default_users(db)
    finally:
        db.close()


@app.get("/")
def root():
    return {"service": settings.app_name, "status": "ok"}
