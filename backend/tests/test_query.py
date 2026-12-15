import pymupdf

from tests.helpers import register


def upload_txt(client, headers, name, text):
    r = client.post("/documents", files={"file": (name, text.encode(), "text/plain")}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_answer_has_a_citation_that_points_at_the_source(client):
    h = register(client)
    text = ("Filler sentence about nothing in particular. " * 60 + "\nThe capital of Lesotho is Maseru.\n"
            + "More filler text about other topics entirely. " * 60)
    doc = upload_txt(client, h, "geo.txt", text)

    r = client.post("/query", json={"question": "What is the capital of Lesotho?"}, headers=h)
    assert r.status_code == 200, r.text
    answer = r.json()
    assert answer["supported"] is True and answer["refusal_reason"] is None
    cit = answer["citations"][0]
    assert cit["marker"] == 1 and cit["doc_id"] == doc["id"]
    assert "[1]" in answer["answer"]

    # Trace the citation back to the source text, exactly like the frontend viewer will
    full = client.get(f"/documents/{doc['id']}", headers=h).json()["full_text"]
    highlighted = full[cit["start_offset"]:cit["end_offset"]]
    assert "Maseru" in highlighted
    chunk = client.get(f"/documents/{doc['id']}/chunks/{cit['chunk_id']}", headers=h).json()
    assert chunk["text"] == highlighted


def test_refuses_when_sources_do_not_support_an_answer(client):
    h = register(client)
    upload_txt(client, h, "geo.txt", "The capital of Lesotho is Maseru.")
    answer = client.post("/query", json={"question": "quantum chromodynamics lagrangian"}, headers=h).json()
    assert answer["supported"] is False
    assert answer["citations"] == []
    assert answer["refusal_reason"]


def test_citation_carries_the_pdf_page(client):
    h = register(client)
    pdf = pymupdf.open()
    pdf.new_page().insert_text((72, 72), "First page about glaciers.")
    pdf.new_page().insert_text((72, 72), "Second page about volcanoes.")
    client.post("/documents", files={"file": ("a.pdf", pdf.tobytes(), "application/pdf")}, headers=h)
    answer = client.post("/query", json={"question": "volcanoes"}, headers=h).json()
    assert answer["citations"][0]["page"] == 2


def test_document_ids_filter_limits_the_search(client):
    h = register(client)
    a = upload_txt(client, h, "a.txt", "Giraffes eat leaves from tall trees.")
    b = upload_txt(client, h, "b.txt", "Penguins live in cold southern regions.")
    only_b = client.post("/query", json={"question": "giraffes leaves", "document_ids": [b["id"]]}, headers=h).json()
    assert only_b["supported"] is False
    only_a = client.post("/query", json={"question": "giraffes leaves", "document_ids": [a["id"]]}, headers=h).json()
    assert only_a["citations"][0]["doc_id"] == a["id"]


def test_queries_never_see_other_users_documents(client):
    h1, h2 = register(client), register(client)
    upload_txt(client, h1, "private.txt", "The vault code is swordfish.")
    answer = client.post("/query", json={"question": "vault code swordfish"}, headers=h2).json()
    assert answer["supported"] is False and answer["citations"] == []