from __future__ import annotations

from typing import Any


class LearningPlanner:
    DOMAIN_LABELS = {
        "security": {"zh": "安全规范", "en": "Security Practices"},
        "engineering_process": {"zh": "工程流程", "en": "Engineering Process"},
        "coding_standard": {"zh": "代码规范", "en": "Coding Standards"},
        "collaboration": {"zh": "协作沟通", "en": "Collaboration"},
        "product_knowledge": {"zh": "业务与产品", "en": "Product Knowledge"},
        "general": {"zh": "基础入职", "en": "Onboarding Basics"},
    }

    def build_plan_draft(
        self,
        title: str,
        language: str,
        employee_profile: dict[str, str],
        analysis: dict[str, Any],
    ) -> dict[str, Any]:
        is_zh = language.startswith("zh")
        domains = analysis.get("domains", [])
        selected_domains = domains[:8] if domains else [{"name": "general", "priority": 1, "evidence": []}]
        if len(selected_domains) < 4:
            fallback = ["general", "engineering_process", "coding_standard", "security"]
            existing = {item["name"] for item in selected_domains}
            for domain in fallback:
                if domain not in existing:
                    selected_domains.append({"name": domain, "priority": 1, "evidence": []})
                if len(selected_domains) >= 4:
                    break

        modules: list[dict[str, Any]] = []
        for idx, domain_item in enumerate(selected_domains, start=1):
            domain = domain_item["name"]
            label = self.DOMAIN_LABELS.get(domain, self.DOMAIN_LABELS["general"])["zh" if is_zh else "en"]
            evidence = domain_item.get("evidence", [])[:3]
            first_ref = evidence[0]["file_name"] if evidence else ("制度文档" if is_zh else "policy docs")

            goal = (
                f"掌握{label}并能够在{employee_profile['department']}岗位中正确执行。"
                if is_zh
                else f"Master {label} and apply it in {employee_profile['department']} work."
            )
            task_items = [
                (f"阅读 {first_ref} 的关键条款" if is_zh else f"Read key sections from {first_ref}"),
                (
                    f"完成一个与{employee_profile['role']}相关的案例演练"
                    if is_zh
                    else f"Complete one {employee_profile['role']}-specific scenario drill"
                ),
                ("提交学习总结并通过测验" if is_zh else "Submit a learning summary and pass a quiz"),
            ]
            acceptance = (
                "测验分数 >= 80，且作业通过管理员审核。"
                if is_zh
                else "Quiz score >= 80 and assignment approved by admin."
            )
            estimated_time = 90 if idx <= 2 else 120

            modules.append(
                {
                    "module_index": idx,
                    "domain": domain,
                    "module_name": label,
                    "goal": goal,
                    "materials": [ref["file_name"] for ref in evidence] or [first_ref],
                    "tasks": task_items,
                    "acceptance": acceptance,
                    "estimated_time": estimated_time,
                    "evidence": evidence,
                }
            )

        description = (
            f"面向 {employee_profile['department']} / {employee_profile['role']} / {employee_profile['level']} 的文档驱动入职计划。"
            if is_zh
            else f"Document-driven onboarding plan for {employee_profile['department']} / {employee_profile['role']} / {employee_profile['level']}."
        )
        return {
            "title": title,
            "description": description,
            "language": language,
            "modules": modules,
        }
