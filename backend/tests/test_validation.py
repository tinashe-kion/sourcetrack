import pytest

from app.validation import (
    MAX_UPLOAD_BYTES,
    ValidationFailure,
    clean_query,
    format_search_results,
    validate_upload,
)


def test_validate_upload_accepts_supported_types_case_insensitively():
    assert validate_upload("Report.PDF", 10) == "pdf"
    assert validate_upload("notes.docx", 10) == "docx"
    assert validate_upload("a.txt", 10) == "txt"
    assert validate_upload("README.md", 10) == "md"


@pytest.mark.parametrize(
    "name,size,status",
    [
        ("virus.exe", 10, 415),
        ("no_extension", 10, 415),
        ("empty.txt", 0, 400),
        ("huge.pdf", MAX_UPLOAD_BYTES + 1, 413),
    ],
)
def test_validate_upload_rejects_bad_files_with_the_right_status(name, size, status):
    with pytest.raises(ValidationFailure) as exc:
        validate_upload(name, size)
    assert exc.value.status_code == status


def test_file_exactly_at_the_limit_is_allowed():
    assert validate_upload("ok.txt", MAX_UPLOAD_BYTES) == "txt"


def test_clean_query_removes_control_characters_and_extra_whitespace():
    assert clean_query("  what   is\x00 RAG?\n\t") == "what is RAG?"


def test_clean_query_rejects_empty_input():
    for bad in ("", "   ", "\x00\x01", None):
        with pytest.raises(ValidationFailure):
            clean_query(bad)


def test_clean_query_caps_the_length():
    assert len(clean_query("a" * 5000)) == 2000


def test_format_search_results_is_numbered_and_citation_ready():
    out = format_search_results(
        [{"doc_id": 1, "chunk_id": 2, "page": 3, "start_offset": 0, "end_offset": 5, "text": "hello"},
         {"doc_id": 1, "chunk_id": 3, "page": None, "start_offset": 6, "end_offset": 9, "text": "x " * 500}]
    )
    lines = out.splitlines()
    assert lines[0].startswith("[1] (doc 1, chunk 2, p.3, chars 0-5)")
    assert lines[1].startswith("[2] (doc 1, chunk 3, no page")
    assert lines[1].endswith("...")