import re
from dataclasses import dataclass
from typing import Any

from app.services.rag.code_extractor import CodeSegment


@dataclass
class CodeChunk:
    text: str
    language: str
    symbol_name: str | None
    symbol_kind: str | None
    start_line: int | None
    end_line: int | None
    source_page: int | None
    source_section: str | None


class CodeChunker:
    def __init__(self, max_tokens: int = 800, overlap_tokens: int = 120) -> None:
        self.max_tokens = max_tokens
        self.overlap_tokens = overlap_tokens
        self._tree_sitter_ready = False
        self._parsers: dict[str, Any] = {}
        self._init_tree_sitter()

    def chunk_segments(self, segments: list[CodeSegment]) -> list[CodeChunk]:
        chunks: list[CodeChunk] = []
        for segment in segments:
            language = segment.language
            built = self._chunk_by_ast(segment.text, language)
            if not built:
                built = self._chunk_by_regex(segment.text, language)
            if not built:
                built = self._chunk_by_window(segment.text, language)

            for chunk in built:
                chunks.append(
                    CodeChunk(
                        text=chunk.text,
                        language=language,
                        symbol_name=chunk.symbol_name,
                        symbol_kind=chunk.symbol_kind,
                        start_line=chunk.start_line,
                        end_line=chunk.end_line,
                        source_page=segment.source_page,
                        source_section=segment.source_section,
                    )
                )
        return chunks

    def _init_tree_sitter(self) -> None:
        try:
            from tree_sitter import Language, Parser
            import tree_sitter_javascript
            import tree_sitter_python
            import tree_sitter_typescript
        except Exception:
            return

        def make_parser(lang_capsule: Any) -> Any:
            parser = Parser()
            try:
                parser.language = Language(lang_capsule)
            except Exception:
                parser.set_language(Language(lang_capsule))
            return parser

        try:
            self._parsers["python"] = make_parser(tree_sitter_python.language())
            self._parsers["javascript"] = make_parser(tree_sitter_javascript.language())
            self._parsers["typescript"] = make_parser(tree_sitter_typescript.language_typescript())
            self._tree_sitter_ready = True
        except Exception:
            self._parsers = {}
            self._tree_sitter_ready = False

    def _chunk_by_ast(self, source: str, language: str) -> list[CodeChunk]:
        if not self._tree_sitter_ready or language not in self._parsers:
            return []

        parser = self._parsers[language]
        source_bytes = source.encode("utf-8")
        tree = parser.parse(source_bytes)
        if not tree:
            return []

        node_types = {
            "python": {"function_definition": "function", "class_definition": "class"},
            "javascript": {"function_declaration": "function", "class_declaration": "class", "method_definition": "method"},
            "typescript": {"function_declaration": "function", "class_declaration": "class", "method_definition": "method"},
        }.get(language, {})

        out: list[CodeChunk] = []

        def walk(node: Any) -> None:
            kind = node_types.get(node.type)
            if kind:
                text = source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="ignore").strip()
                if text:
                    symbol_name = self._extract_symbol_name(text, language, node.type)
                    for piece in self._split_if_needed(text):
                        out.append(
                            CodeChunk(
                                text=piece,
                                language=language,
                                symbol_name=symbol_name,
                                symbol_kind=kind,
                                start_line=node.start_point[0] + 1,
                                end_line=node.end_point[0] + 1,
                                source_page=None,
                                source_section=None,
                            )
                        )
            for child in node.children:
                walk(child)

        walk(tree.root_node)
        return out

    def _chunk_by_regex(self, source: str, language: str) -> list[CodeChunk]:
        patterns = {
            "python": re.compile(r"(?=^\s*(?:def|class)\s+)", re.MULTILINE),
            "javascript": re.compile(r"(?=^\s*(?:function\s+|class\s+|const\s+\w+\s*=\s*\())", re.MULTILINE),
            "typescript": re.compile(r"(?=^\s*(?:function\s+|class\s+|interface\s+|const\s+\w+\s*=\s*\())", re.MULTILINE),
        }
        pattern = patterns.get(language)
        if not pattern:
            return []

        parts = [part.strip() for part in pattern.split(source) if part.strip()]
        chunks: list[CodeChunk] = []
        for part in parts:
            symbol = self._extract_symbol_name(part, language, "")
            kind = "class" if part.lstrip().startswith("class ") else "function"
            for piece in self._split_if_needed(part):
                chunks.append(
                    CodeChunk(
                        text=piece,
                        language=language,
                        symbol_name=symbol,
                        symbol_kind=kind,
                        start_line=None,
                        end_line=None,
                        source_page=None,
                        source_section=None,
                    )
                )
        return chunks

    def _chunk_by_window(self, source: str, language: str) -> list[CodeChunk]:
        lines = source.splitlines()
        if not lines:
            return []

        chunks: list[CodeChunk] = []
        start = 0
        step = max(5, int(120 * (1 - 0.12)))
        while start < len(lines):
            end = min(len(lines), start + 120)
            piece = "\n".join(lines[start:end]).strip()
            if piece:
                chunks.append(
                    CodeChunk(
                        text=piece,
                        language=language,
                        symbol_name=None,
                        symbol_kind=None,
                        start_line=start + 1,
                        end_line=end,
                        source_page=None,
                        source_section=None,
                    )
                )
            if end == len(lines):
                break
            start += step
        return chunks

    def _split_if_needed(self, text: str) -> list[str]:
        words = text.split()
        if len(words) <= self.max_tokens:
            return [text]

        chunks: list[str] = []
        start = 0
        while start < len(words):
            end = min(len(words), start + self.max_tokens)
            chunks.append(" ".join(words[start:end]))
            if end == len(words):
                break
            start = max(0, end - self.overlap_tokens)
        return chunks

    def _extract_symbol_name(self, text: str, language: str, node_type: str) -> str | None:
        if language == "python":
            match = re.search(r"^(?:def|class)\s+([A-Za-z_][\w]*)", text, re.MULTILINE)
            return match.group(1) if match else None
        if language in {"javascript", "typescript"}:
            match = re.search(r"^(?:function|class)\s+([A-Za-z_$][\w$]*)", text, re.MULTILINE)
            if match:
                return match.group(1)
            if node_type == "method_definition":
                match = re.search(r"^\s*([A-Za-z_$][\w$]*)\s*\(", text, re.MULTILINE)
                return match.group(1) if match else None
        return None
