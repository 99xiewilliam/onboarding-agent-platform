from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import Document, DocumentChunk, DocumentStatus


class DocumentAnalyzer:
    DOMAIN_RULES: dict[str, tuple[str, ...]] = {
        "security": ("安全", "合规", "权限", "漏洞", "secret", "security", "compliance", "permission"),
        "engineering_process": ("流程", "提测", "发布", "review", "pr", "merge", "git", "ci", "deploy"),
        "coding_standard": ("规范", "代码风格", "lint", "测试", "单元测试", "code style", "test"),
        "collaboration": ("沟通", "汇报", "对齐", "协作", "会议", "escalation", "sync", "channel"),
        "product_knowledge": ("业务", "产品", "用户", "场景", "需求", "domain", "customer", "feature"),
    }

    MUST_PATTERNS = re.compile(r"(必须|应当|需|禁止|不得|must|should|required|never)", re.IGNORECASE)
    ACTION_PATTERNS = re.compile(
        r"(提交|创建|阅读|检查|完成|执行|review|open|write|run|implement|follow|learn|study)",
        re.IGNORECASE,
    )

    def analyze(
        self,
        db: Session,
        organization_id: int,
        document_ids: list[int] | None = None,
        tags: list[str] | None = None,  # reserved for future tagging support
    ) -> dict[str, Any]:
        del tags
        query = (
            db.query(DocumentChunk, Document)
            .join(Document, Document.id == DocumentChunk.document_id)
            .filter(
                DocumentChunk.organization_id == organization_id,
                Document.organization_id == organization_id,
                Document.is_deleted.is_(False),
                Document.ingest_status == DocumentStatus.INGESTED.value,
            )
            .order_by(DocumentChunk.created_at.desc())
        )
        if document_ids:
            query = query.filter(DocumentChunk.document_id.in_(document_ids))
        rows = query.limit(1200).all()

        domain_counter: Counter[str] = Counter()
        domain_evidence: dict[str, list[dict[str, Any]]] = defaultdict(list)
        intents: list[dict[str, str]] = []
        action_items: list[dict[str, Any]] = []
        constraints: list[dict[str, Any]] = []

        for chunk, document in rows:
            text = (chunk.text or "").strip()
            if not text:
                continue

            evidence = {
                "chunk_id": chunk.id,
                "document_id": document.id,
                "file_name": document.file_name,
                "title": chunk.title,
                "source_page": chunk.source_page,
                "snippet": text[:220],
            }

            lowered = text.lower()
            matched_domains: list[str] = []
            for domain, keywords in self.DOMAIN_RULES.items():
                if any(keyword in lowered for keyword in keywords):
                    matched_domains.append(domain)
            if not matched_domains:
                matched_domains = ["general"]

            for domain in matched_domains:
                domain_counter[domain] += 1
                if len(domain_evidence[domain]) < 8:
                    domain_evidence[domain].append(evidence)

            lines = [line.strip(" -\t") for line in text.splitlines() if line.strip()]
            for line in lines[:10]:
                if self.MUST_PATTERNS.search(line):
                    intents.append({"type": "must_know", "text": line[:180]})
                if "禁止" in line or "不得" in line or "never" in line.lower():
                    constraints.append({"type": "prohibition", "text": line[:180], "evidence": evidence})
                if self.ACTION_PATTERNS.search(line):
                    action_items.append({"text": line[:180], "evidence": evidence})

        domains = []
        for name, count in domain_counter.most_common():
            domains.append(
                {
                    "name": name,
                    "priority": count,
                    "evidence": domain_evidence.get(name, []),
                }
            )

        risks: list[str] = []
        if not rows:
            risks.append("No ingested document chunks were available for analysis.")
        if len(domains) < 3:
            risks.append("Domain coverage is narrow; generated plan may be generic.")
        if len(action_items) < 6:
            risks.append("Action item extraction is sparse; manual review is recommended.")

        return {
            "domains": domains,
            "intents": intents[:60],
            "action_items": action_items[:80],
            "constraints": constraints[:40],
            "risks": risks,
            "summary": f"Analyzed {len(rows)} chunks across {len(domains)} domains.",
        }
