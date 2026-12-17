"""Feature 8: approved outside sources.

Only sites in APPROVED_SOURCES may be used. Right now that is just Wikipedia, which has a free
API and needs no key. The MCP server and the backend both use search_references().
"""
import httpx

APPROVED_SOURCES = {"wikipedia": "https://en.wikipedia.org/w/api.php"}
HEADERS = {"User-Agent": "SourceTrack/1.0 (student research project)"}


def search_references(query: str, limit: int = 3) -> list[dict]:
    """Search Wikipedia and return up to `limit` short intros: {title, url, extract}."""
    query = " ".join(query.split())[:300]
    if not query:
        return []
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query,
        "gsrlimit": max(1, min(limit, 5)),
        "prop": "extracts|info",
        "exintro": 1,
        "explaintext": 1,
        "exsentences": 4,
        "inprop": "url",
    }
    try:
        response = httpx.get(APPROVED_SOURCES["wikipedia"], params=params, headers=HEADERS, timeout=10)
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
    except (httpx.HTTPError, ValueError):
        return []
    results = sorted(pages.values(), key=lambda p: p.get("index", 0))
    return [
        {"title": p["title"], "url": p.get("fullurl", ""), "extract": p.get("extract", "")[:1200]}
        for p in results
        if p.get("extract")
    ]
