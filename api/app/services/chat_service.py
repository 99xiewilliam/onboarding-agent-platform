import json
from typing import Generator

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import ChatMessage, ChatSession, LearningPlan, LearningTask, ProgressEvent, User
from app.services.rag.chat_generator import ChatGenerator
from app.services.rag.embedding_client import EmbeddingClient
from app.services.rag.query_rewriter import QueryRewriter
from app.services.rag.retriever import HybridRetriever


class ChatService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.embedder = EmbeddingClient()
        self.retriever = HybridRetriever()
        self.generator = ChatGenerator()
        self.rewriter = QueryRewriter()

    def stream_chat(
        self,
        db: Session,
        user: User,
        message: str,
        session_id: int | None,
        language: str = "zh",
        display_message: str | None = None,
    ) -> Generator[str, None, None]:
        session = self._get_or_create_session(db, user, session_id)
        yield self._sse({"type": "meta", "session_id": session.id})

        stored_user_message = (display_message or message).strip()
        db.add(ChatMessage(session_id=session.id, role="user", content=stored_user_message, citations=[]))
        db.commit()

        self._update_session_title_if_needed(db, session, stored_user_message)

        rewritten = self.rewriter.rewrite(message)
        query_embedding = self.embedder.embed_texts([rewritten])[0]
        retrieved = self.retriever.retrieve(db, rewritten, query_embedding)

        context_lines = []
        citations = []
        budget = self.settings.rag_context_token_budget
        used = 0
        for item in retrieved:
            tokens = len(item.text.split())
            if used + tokens > budget:
                break
            used += tokens
            context_lines.append(f"[chunk:{item.chunk_id}] {item.text}")
            citations.append(
                {
                    "chunk_id": item.chunk_id,
                    "document_id": item.document_id,
                    "file_name": item.file_name,
                    "source_page": item.source_page,
                    "title": item.title,
                    "chunk_type": item.chunk_type,
                    "language": item.language,
                    "symbol_name": item.symbol_name,
                    "symbol_kind": item.symbol_kind,
                    "start_line": item.start_line,
                    "end_line": item.end_line,
                }
            )

        learner_state = self._build_learner_state(db, user)
        context = "\n".join(context_lines)

        if not context.strip():
            fallback = "未在制度文档中检索到可靠依据，请让管理员补充相关制度或技能规范文档。"
            yield self._sse({"type": "token", "content": fallback})
            yield self._sse({"type": "suggestion", "content": "你可以先问：公司的代码提交流程是什么？"})
            yield self._sse({"type": "done"})
            db.add(ChatMessage(session_id=session.id, role="assistant", content=fallback, citations=[]))
            db.add(ProgressEvent(organization_id=user.organization_id, user_id=user.id, event_type="chat_answered", payload={"session_id": session.id}))
            db.commit()
            return

        system_prompt = (
            "你是企业入职培训导师。"
            "请基于制度与规范进行可执行指导，答案要分步骤并可验证。"
            "如果缺少依据要明确告知。"
            f"当前学员状态：{learner_state}"
            f"输出语言：{language}"
        )
        user_prompt = f"用户问题：{rewritten}\n\n可用知识库上下文：\n{context}"

        assistant_text = ""
        yield self._sse({"type": "citation", "citations": citations})
        for token in self.generator.stream_answer(system_prompt, user_prompt):
            assistant_text += token
            yield self._sse({"type": "token", "content": token})

        suggestion = "下一步建议：完成当前阶段任务后，提交一个实践作业并请求我点评。"
        yield self._sse({"type": "suggestion", "content": suggestion})
        yield self._sse({"type": "done"})

        db.add(ChatMessage(session_id=session.id, role="assistant", content=assistant_text, citations=citations))
        db.add(ProgressEvent(organization_id=user.organization_id, user_id=user.id, event_type="chat_answered", payload={"session_id": session.id}))
        db.commit()

    def list_sessions(self, db: Session, user: User) -> list[dict]:
        sessions = (
            db.query(ChatSession)
            .filter(ChatSession.user_id == user.id, ChatSession.organization_id == user.organization_id)
            .order_by(ChatSession.created_at.desc())
            .all()
        )

        items: list[dict] = []
        for session in sessions:
            messages = (
                db.query(ChatMessage)
                .filter(ChatMessage.session_id == session.id)
                .order_by(ChatMessage.created_at.asc())
                .all()
            )
            last_preview = ""
            if messages:
                last_preview = messages[-1].content[:96]
            items.append(
                {
                    "id": session.id,
                    "title": session.title,
                    "created_at": session.created_at,
                    "last_message_preview": last_preview,
                    "message_count": len(messages),
                }
            )
        return items

    def create_session(self, db: Session, user: User, title: str | None = None) -> ChatSession:
        session = ChatSession(
            organization_id=user.organization_id,
            user_id=user.id,
            title=title or self._default_session_title(user.language),
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    def get_session_messages(self, db: Session, user: User, session_id: int) -> list[ChatMessage] | None:
        session = self._get_session_or_none(db, user, session_id)
        if not session:
            return None
        return (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )

    def update_session_title(self, db: Session, user: User, session_id: int, title: str) -> ChatSession | None:
        session = self._get_session_or_none(db, user, session_id)
        if not session:
            return None
        session.title = title.strip()[:80] if title.strip() else self._default_session_title(user.language)
        db.commit()
        db.refresh(session)
        return session

    def delete_session(self, db: Session, user: User, session_id: int) -> bool:
        session = self._get_session_or_none(db, user, session_id)
        if not session:
            return False

        db.query(ChatMessage).filter(ChatMessage.session_id == session.id).delete()
        db.delete(session)
        db.commit()
        return True

    def _get_or_create_session(self, db: Session, user: User, session_id: int | None) -> ChatSession:
        if session_id:
            existing = self._get_session_or_none(db, user, session_id)
            if existing:
                return existing

        new_session = ChatSession(
            organization_id=user.organization_id,
            user_id=user.id,
            title=self._default_session_title(user.language),
        )
        db.add(new_session)
        db.commit()
        db.refresh(new_session)
        return new_session

    def _get_session_or_none(self, db: Session, user: User, session_id: int) -> ChatSession | None:
        return (
            db.query(ChatSession)
            .filter(
                ChatSession.id == session_id,
                ChatSession.user_id == user.id,
                ChatSession.organization_id == user.organization_id,
            )
            .first()
        )

    def _update_session_title_if_needed(self, db: Session, session: ChatSession, first_message: str) -> None:
        default_titles = {"Onboarding Coach", "新会话", "New Session"}
        if session.title not in default_titles:
            return
        trimmed = first_message.strip().replace("\n", " ")
        if not trimmed:
            return
        session.title = trimmed[:24] + ("..." if len(trimmed) > 24 else "")
        db.commit()

    def _default_session_title(self, language: str | None) -> str:
        return "New Session" if language == "en" else "新会话"

    def _build_learner_state(self, db: Session, user: User) -> str:
        published_plan = (
            db.query(LearningPlan)
            .filter(LearningPlan.organization_id == user.organization_id, LearningPlan.status == "published")
            .order_by(LearningPlan.updated_at.desc())
            .first()
        )
        if not published_plan:
            return "尚未发布学习计划"

        tasks = (
            db.query(LearningTask)
            .filter(LearningTask.plan_id == published_plan.id)
            .order_by(LearningTask.order_index.asc())
            .all()
        )
        titles = [task.title for task in tasks[:5]]
        return f"当前计划：{published_plan.name}; 关键任务：{' | '.join(titles)}"

    def _sse(self, payload: dict) -> str:
        return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
