import pytest

from app.chunking import chunk_pages


def make_text(n_words: int) -> str:
    return " ".join(f"word{i}" for i in range(n_words))


def test_offsets_roundtrip_single_page():
    pages = [(None, make_text(800))]
    full, chunks = chunk_pages(pages, max_chars=300, overlap=50)
    assert len(chunks) > 3
    for c in chunks:
        assert full[c.start_offset:c.end_offset] == c.text
        assert len(c.text) <= 300


def test_pages_and_offsets_multi_page():
    pages = [(1, make_text(300)), (2, make_text(300)), (4, "short last page")]
    full, chunks = chunk_pages(pages, max_chars=400, overlap=60)
    assert {c.page for c in chunks} == {1, 2, 4}
    for c in chunks:
        assert full[c.start_offset:c.end_offset] == c.text
    assert [c.index for c in chunks] == list(range(len(chunks)))
    assert chunks[-1].text == "short last page"


def test_covers_whole_text():
    text = make_text(500)
    full, chunks = chunk_pages([(None, text)], max_chars=250, overlap=40)
    assert chunks[0].start_offset == 0
    assert chunks[-1].end_offset == len(text)
    for a, b in zip(chunks, chunks[1:]):
        assert b.start_offset <= a.end_offset  # overlap, no gaps


def test_long_word_without_spaces_still_terminates():
    full, chunks = chunk_pages([(None, "x" * 2500)], max_chars=1000, overlap=100)
    assert len(chunks) >= 3
    for c in chunks:
        assert full[c.start_offset:c.end_offset] == c.text


def test_bad_overlap():
    with pytest.raises(ValueError):
        chunk_pages([(None, "hello")], max_chars=100, overlap=100)