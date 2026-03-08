import re
from dataclasses import dataclass


@dataclass
class CodeSegment:
    text: str
    language: str
    source_page: int | None = None
    source_section: str | None = None


class CodeExtractor:
    FENCED_RE = re.compile(r"```([\w+-]*)\n(.*?)```", re.DOTALL)

    @staticmethod
    def extract(text: str) -> list[CodeSegment]:
        fenced = CodeExtractor._extract_fenced(text)
        if fenced:
            return fenced
        return CodeExtractor._extract_heuristic(text)

    @staticmethod
    def _extract_fenced(text: str) -> list[CodeSegment]:
        segments: list[CodeSegment] = []
        for match in CodeExtractor.FENCED_RE.finditer(text):
            language = (match.group(1) or "").strip().lower() or "unknown"
            body = (match.group(2) or "").strip()
            if not body:
                continue
            segments.append(CodeSegment(text=body, language=CodeExtractor._normalize_language(language)))
        return segments

    @staticmethod
    def _extract_heuristic(text: str) -> list[CodeSegment]:
        lines = text.splitlines()
        blocks: list[list[str]] = []
        current: list[str] = []

        def flush() -> None:
            nonlocal current
            if len(current) >= 4:
                blocks.append(current)
            current = []

        for line in lines:
            stripped = line.rstrip()
            if CodeExtractor._looks_like_code_line(stripped):
                current.append(stripped)
            else:
                flush()
        flush()

        segments: list[CodeSegment] = []
        for block in blocks:
            body = "\n".join(block).strip()
            if body:
                segments.append(CodeSegment(text=body, language=CodeExtractor._guess_language(body)))
        return segments

    @staticmethod
    def _looks_like_code_line(line: str) -> bool:
        if not line:
            return False
        indicators = ["def ", "class ", "function ", "=>", "{", "}", ";", "import ", "from "]
        return line.startswith(("    ", "\t")) or any(token in line for token in indicators)

    @staticmethod
    def _guess_language(body: str) -> str:
        lower = body.lower()
        if "def " in lower or "import " in lower and "from " in lower:
            return "python"
        if "interface " in lower or ": string" in lower or ": number" in lower:
            return "typescript"
        if "function " in lower or "const " in lower or "=>" in lower:
            return "javascript"
        return "unknown"

    @staticmethod
    def _normalize_language(language: str) -> str:
        mapping = {
            "py": "python",
            "python": "python",
            "js": "javascript",
            "javascript": "javascript",
            "ts": "typescript",
            "typescript": "typescript",
        }
        return mapping.get(language.lower(), "unknown")
