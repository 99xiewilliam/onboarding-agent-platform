import re
from dataclasses import dataclass


@dataclass
class Chunk:
    index: int
    text: str
    title: str | None
    source_page: int | None


class Chunker:
    @staticmethod
    def clean_text(text: str) -> str:
        text = re.sub(r"\r", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        return text.strip()

    @staticmethod
    def split_by_headings(text: str) -> list[tuple[str | None, str]]:
        lines = text.split("\n")
        blocks: list[tuple[str | None, str]] = []
        current_title: str | None = None
        current_lines: list[str] = []

        for line in lines:
            stripped = line.strip()
            is_heading = stripped.startswith("#") or re.match(r"^第[一二三四五六七八九十\d]+[章节]", stripped)
            if is_heading and current_lines:
                blocks.append((current_title, "\n".join(current_lines).strip()))
                current_lines = []
                current_title = stripped.lstrip("# ")
                continue

            if is_heading:
                current_title = stripped.lstrip("# ")
                continue

            current_lines.append(line)

        if current_lines:
            blocks.append((current_title, "\n".join(current_lines).strip()))

        return [(title, body) for title, body in blocks if body.strip()]

    @staticmethod
    def to_chunks(text: str, chunk_size: int, chunk_overlap: int) -> list[Chunk]:
        clean = Chunker.clean_text(text)
        heading_blocks = Chunker.split_by_headings(clean)
        chunks: list[Chunk] = []
        idx = 0

        for title, block in heading_blocks:
            words = block.split()
            if not words:
                continue

            start = 0
            while start < len(words):
                end = min(start + chunk_size, len(words))
                piece = " ".join(words[start:end]).strip()
                if piece:
                    chunks.append(Chunk(index=idx, text=piece, title=title, source_page=None))
                    idx += 1
                if end == len(words):
                    break
                start = max(0, end - chunk_overlap)

        return chunks
