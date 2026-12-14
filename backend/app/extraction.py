import io
import re

import docx
import pymupdf

Pages = list[tuple[int | None, str]]  # (page_number or None, text)


class ExtractionError(Exception):
    pass


def clean_text(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf(data: bytes) -> tuple[Pages, int]:
    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise ExtractionError("The PDF is password protected.")
            pages = [(i + 1, clean_text(p.get_text("text"))) for i, p in enumerate(pdf)]
            page_count = pdf.page_count
    except ExtractionError:
        raise
    except Exception as e:
        raise ExtractionError(f"Could not read PDF: {e}") from e
    pages = [(n, t) for n, t in pages if t]
    if not pages:
        raise ExtractionError("No extractable text found (is this a scanned PDF?).")
    return pages, page_count


def extract_docx(data: bytes) -> tuple[Pages, int]:
    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as e:
        raise ExtractionError(f"Could not read DOCX: {e}") from e
    text = clean_text("\n".join(p.text for p in document.paragraphs))
    if not text:
        raise ExtractionError("No extractable text found in the DOCX.")
    return [(None, text)], 1


def extract_txt(data: bytes) -> tuple[Pages, int]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("latin-1")
    text = clean_text(text)
    if not text:
        raise ExtractionError("The text file has no content.")
    return [(None, text)], 1


def extract_pages(data: bytes, source_type: str) -> tuple[Pages, int]:
    if source_type == "pdf":
        return extract_pdf(data)
    if source_type == "docx":
        return extract_docx(data)
    if source_type in ("txt", "md"):
        return extract_txt(data)
    raise ExtractionError(f"Unsupported source type: {source_type}")