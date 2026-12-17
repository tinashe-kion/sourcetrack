from agent.hooks import adapt_search_results


def test_adapts_mcp_citation_fields():
    response = [
        {
            "text": "SourceTrack uses document retrieval.",
            "score": 0.95,
            "citation": {
                "chunk_id": "chunk-123",
                "document_id": "doc-456",
                "filename": "report.pdf",
                "page_number": 2,
                "char_start": 10,
                "char_end": 55,
            },
        }
    ]

    result = adapt_search_results(response)

    assert result["results"][0] == {
        "doc_id": "doc-456",
        "chunk_id": "chunk-123",
        "page": 2,
        "start_offset": 10,
        "end_offset": 55,
        "text": "SourceTrack uses document retrieval.",
    }


def test_adapts_mcp_text_content_response():
    response = {
        "content": [
            {
                "type": "text",
                "text": '[{"text": "Evidence", "citation": '
                '{"document_id": "doc-1", "chunk_id": "chunk-1", '
                '"page_number": 1, "char_start": 0, "char_end": 8}}]',
            }
        ]
    }

    result = adapt_search_results(response)

    assert result["results"][0]["doc_id"] == "doc-1"
    assert result["results"][0]["page"] == 1


def test_handles_invalid_response():
    assert adapt_search_results("not JSON") == {"results": []}
    assert adapt_search_results(None) == {"results": []}


def test_handles_empty_results():
    assert adapt_search_results([]) == {"results": []}
