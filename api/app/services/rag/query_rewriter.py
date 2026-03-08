import re


class QueryRewriter:
    @staticmethod
    def rewrite(query: str) -> str:
        normalized = re.sub(r"\s+", " ", query).strip()
        replacements = {
            "代码规范": "编码规范",
            "入职流程": "新人入职流程",
            "提交代码": "代码提交流程",
        }
        for source, target in replacements.items():
            normalized = normalized.replace(source, target)
        return normalized
