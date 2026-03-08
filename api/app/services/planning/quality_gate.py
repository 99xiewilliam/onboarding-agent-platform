from __future__ import annotations

from typing import Any


class QualityGate:
    def evaluate(self, analysis: dict[str, Any], draft: dict[str, Any]) -> dict[str, Any]:
        modules = draft.get("modules", [])
        domains = analysis.get("domains", [])

        key_domains = [item.get("name", "general") for item in domains[:5]]
        covered_domains = {module.get("domain") for module in modules}
        coverage_ratio = 1.0 if not key_domains else sum(1 for d in key_domains if d in covered_domains) / len(key_domains)

        evidence_ready = 0
        for module in modules:
            if module.get("evidence"):
                evidence_ready += 1
        evidence_ratio = 0.0 if not modules else evidence_ready / len(modules)

        confidence = max(0.2, min(0.98, coverage_ratio * 0.55 + evidence_ratio * 0.45))

        risks: list[str] = list(analysis.get("risks", []))
        if coverage_ratio < 0.8:
            risks.append("Key domain coverage below 80%.")
        if evidence_ratio < 0.8:
            risks.append("Evidence linkage is incomplete for part of the modules.")

        return {
            "coverage_ratio": round(coverage_ratio, 3),
            "evidence_ratio": round(evidence_ratio, 3),
            "confidence": round(confidence, 3),
            "key_domains": key_domains,
            "risks": risks,
            "summary": f"Coverage {coverage_ratio:.0%}, evidence completeness {evidence_ratio:.0%}.",
        }
