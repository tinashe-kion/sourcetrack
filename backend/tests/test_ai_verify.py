from app.ai.model_output import ModelCitation
from app.ai.verify import build_citations, markers_consistent
from app.ai_schemas import Citation, RetrievedChunk

CHUNK = RetrievedChunk(
    chunk_id=7, doc_id=2, title="Report", page=3,
    start_offset=100, end_offset=131,
    text="The study found a 12% increase.", score=0.9,
)


def test_valid_quote_gets_real_offsets():
    raw = [ModelCitation(marker=1, chunk_id=7, quote="12% increase")]
    result = build_citations(raw, [CHUNK])
    assert result[0].start_offset == 118
    assert result[0].end_offset == 130
    assert result[0].doc_id == 2
    assert result[0].page == 3


def test_unknown_chunk_is_rejected():
    raw = [ModelCitation(marker=1, chunk_id=99, quote="12% increase")]
    assert build_citations(raw, [CHUNK]) is None


def test_invented_quote_is_rejected():
    raw = [ModelCitation(marker=1, chunk_id=7, quote="a 50% decrease")]
    assert build_citations(raw, [CHUNK]) is None


def test_empty_quote_is_rejected():
    raw = [ModelCitation(marker=1, chunk_id=7, quote="   ")]
    assert build_citations(raw, [CHUNK]) is None


def test_markers_match_answer_text():
    cites = [Citation(marker=1, doc_id=2, chunk_id=7, start_offset=0, end_offset=1)]
    assert markers_consistent("Increase of 12% [1].", cites)
    assert not markers_consistent("Increase of 12% [2].", cites)
    assert not markers_consistent("Increase of 12%.", cites)