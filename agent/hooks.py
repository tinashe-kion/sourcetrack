"""Adapters for connecting MCP search results to SourceTrack backend hooks."""

import json
from typing import Any


def adapt_search_results(response: Any) -> dict:
    """Convert MCP search results into the backend citation format."""

    if isinstance(response, str):
        try:
            response = json.loads(response)
        except ValueError:
            return {"results": []}

    if isinstance(response, dict) and "content" in response:
        response = response["content"]

    if isinstance(response, list) and response:
        if all(isinstance(item, dict) and item.get("type") == "text"
               for item in response):
            try:
                response = json.loads(response[0]["text"])
            except (ValueError, KeyError):
                return {"results": []}

    if isinstance(response, dict) and "results" in response:
        response = response["results"]

    if not isinstance(response, list):
        return {"results": []}

    results = []

    for item in response:
        if not isinstance(item, dict):
            continue

        citation = item.get("citation", {})
        if not isinstance(citation, dict):
            citation = {}

        results.append({
            "doc_id": citation.get("document_id"),
            "chunk_id": citation.get("chunk_id"),
            "page": citation.get("page_number"),
            "start_offset": citation.get("char_start"),
            "end_offset": citation.get("char_end"),
            "text": item.get("text", ""),
        })

    return {"results": results}
