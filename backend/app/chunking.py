from dataclasses import dataclass

PAGE_SEPARATOR = "\n\n"


@dataclass
class ChunkData:
    index: int
    page: int | None
    start_offset: int  # into the returned full_text
    end_offset: int    # exclusive
    text: str


def _split_spans(text: str, max_chars: int, overlap: int) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    n = len(text)
    pos = 0
    while pos < n:
        end = min(pos + max_chars, n)
        if end < n:  # try to end on a line break or space
            cut = max(text.rfind("\n", pos, end), text.rfind(" ", pos, end))
            if cut > pos + max_chars // 2:
                end = cut
        s, e = pos, end
        while s < e and text[s].isspace():
            s += 1
        while e > s and text[e - 1].isspace():
            e -= 1
        if e > s:
            spans.append((s, e))
        if end >= n:
            break
        nxt = end - overlap
        if nxt <= pos:
            nxt = end
        while nxt < end and not text[nxt - 1].isspace():  # start next chunk on a word boundary
            nxt += 1
        pos = nxt
    return spans


def chunk_pages(
    pages: list[tuple[int | None, str]], max_chars: int = 1000, overlap: int = 150
) -> tuple[str, list[ChunkData]]:
    """Return (full_text, chunks). Invariant: full_text[c.start_offset:c.end_offset] == c.text.
    Chunks never cross page boundaries, so each chunk has exactly one page number."""
    if overlap >= max_chars:
        raise ValueError("overlap must be smaller than max_chars")
    parts: list[str] = []
    chunks: list[ChunkData] = []
    offset = 0
    for page_no, text in pages:
        for s, e in _split_spans(text, max_chars, overlap):
            chunks.append(ChunkData(len(chunks), page_no, offset + s, offset + e, text[s:e]))
        parts.append(text)
        offset += len(text) + len(PAGE_SEPARATOR)
    return PAGE_SEPARATOR.join(parts), chunks