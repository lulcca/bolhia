import re
from dataclasses import dataclass

MAX_CHARS = 1_500  # ~375 tokens: small enough to be precise, big enough to keep a section together
OVERLAP_CHARS = 200

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
PARAGRAPH_BREAK = re.compile(r"\n\s*\n")


@dataclass(frozen=True)
class Chunk:
    heading: str  # heading path, e.g. "Menu > Breads"
    content: str

    @property
    def text(self) -> str:
        """What gets embedded and shown to the model: the heading path gives the chunk context on its own."""
        return f"{self.heading}\n\n{self.content}" if self.heading else self.content


def chunk_document(document: str, max_chars: int = MAX_CHARS) -> list[Chunk]:
    """Splits Markdown by its own headings; long sections are split again by paragraphs."""
    chunks: list[Chunk] = []
    path: list[tuple[int, str]] = []  # (level, title) of the headings above the current line
    lines: list[str] = []
    in_code_block = False

    def close_section() -> None:
        content = "\n".join(lines).strip()
        heading = " > ".join(title for _, title in path)
        chunks.extend(Chunk(heading, piece) for piece in split_section(content, max_chars) if content)
        lines.clear()

    for line in document.splitlines():
        if line.lstrip().startswith("```"):
            in_code_block = not in_code_block  # a "# comment" inside code is not a heading
        match = None if in_code_block else HEADING.match(line)
        if match:
            close_section()
            level = len(match.group(1))
            path = [(lvl, title) for lvl, title in path if lvl < level] + [(level, match.group(2))]
        else:
            lines.append(line)
    close_section()
    return chunks


def split_section(content: str, max_chars: int) -> list[str]:
    if len(content) <= max_chars:
        return [content]

    paragraphs = [
        piece
        for paragraph in PARAGRAPH_BREAK.split(content)
        for piece in split_long_paragraph(paragraph.strip(), max_chars)
        if piece
    ]
    pieces: list[str] = []
    current: list[str] = []
    for paragraph in paragraphs:
        if current and len("\n\n".join([*current, paragraph])) > max_chars:
            pieces.append("\n\n".join(current))
            # Overlap: repeat the last paragraph, so an answer split across two pieces keeps its context.
            previous = current[-1]
            current = [previous] if len(previous) + len(paragraph) + 2 <= max_chars else []
        current.append(paragraph)
    pieces.append("\n\n".join(current))
    return pieces


def split_long_paragraph(paragraph: str, max_chars: int) -> list[str]:
    """Last resort for a single paragraph bigger than the limit: fixed windows that overlap."""
    if len(paragraph) <= max_chars:
        return [paragraph]
    step = max_chars - OVERLAP_CHARS
    return [paragraph[start : start + max_chars] for start in range(0, len(paragraph) - OVERLAP_CHARS, step)]
