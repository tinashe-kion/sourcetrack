"""Pure validation/formatting helpers. Used by the API AND by the agent hooks."""
import os
import re

ALLOWED_EXTENSIONS = {".pdf": "pdf", ".docx": "docx", ".txt": "txt", ".md": "md"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB (matches the frontend limit)
MAX_QUERY_CHARS = 2000

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class ValidationFailure(ValueError):
    """A ValueError that also carries the HTTP status code the API should return."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def validate_upload(filename: str, size: int) -> str:
    """Return the source type ('pdf'|'docx'|'txt'|'md') or raise ValidationFailure."""
    ext = os.path.splitext((filename or "").lower())[1]
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationFailure(
            f"Unsupported file type '{ext or 'unknown'}'. Allowed: PDF, DOCX, TXT, MD.", 415
        )
    if size == 0:
        raise ValidationFailure("The file is empty.", 400)
    if size > MAX_UPLOAD_BYTES:
        raise ValidationFailure(f"File too large (max {MAX_UPLOAD_BYTES // (1024 * 1024)} MB).", 413)
    return ALLOWED_EXTENSIONS[ext]


def clean_query(query: str) -> str:
    """Strip control chars, collapse whitespace, cap length. Raise ValidationFailure if empty."""
    query = _CONTROL_CHARS.sub("", query or "")
    query = re.sub(r"\s+", " ", query).strip()
    if not query:
        raise ValidationFailure("The query is empty.", 400)
    return query[:MAX_QUERY_CHARS]


def format_search_results(results: list[dict], max_chars: int = 400) -> str:
    """Turn search result dicts into a numbered, citation-ready text block."""
    lines = []
    for i, r in enumerate(results, start=1):
        page = r.get("page")
        where = f"p.{page}" if page else "no page"
        text = " ".join(str(r.get("text", "")).split())
        if len(text) > max_chars:
            text = text[:max_chars].rstrip() + "..."
        lines.append(
            f"[{i}] (doc {r.get('doc_id')}, chunk {r.get('chunk_id')}, {where}, "
            f"chars {r.get('start_offset')}-{r.get('end_offset')}) {text}"
        )
    return "\n".join(lines)