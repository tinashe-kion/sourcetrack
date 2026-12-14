import io

import docx
import pymupdf

from tests.helpers import register


def upload(client, headers, name, data, mime="application/octet-stream", tags=""):
    return client.post("/documents", files={"file": (name, data, mime)}, data={"tags": tags}, headers=headers)


def test_txt_upload_list_detail_chunks_delete(client):
    h = register(client)
    content = ("Filler sentence about nothing in particular. " * 60 + "\nThe capital of Lesotho is Maseru.\n"
               + "More filler text about other topics entirely. " * 60).encode()
    r = upload(client, h, "notes.txt", content, "text/plain", tags="Geo, test, geo")
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["title"] == "notes.txt" and doc["source_type"] == "txt" and doc["status"] == "ready"
    assert doc["tags"] == ["geo", "test"] and doc["chunk_count"] > 1

    assert [d["id"] for d in client.get("/documents", headers=h).json()] == [doc["id"]]
    assert client.get("/documents?tag=geo", headers=h).json()[0]["id"] == doc["id"]
    assert client.get("/documents?tag=nope", headers=h).json() == []

    full = client.get(f"/documents/{doc['id']}", headers=h).json()["full_text"]
    chunks = client.get(f"/documents/{doc['id']}/chunks", headers=h).json()
    assert len(chunks) == doc["chunk_count"]
    for c in chunks:  # the citation guarantee: offsets point at exactly the chunk text
        assert full[c["start_offset"]:c["end_offset"]] == c["text"]
    one = client.get(f"/documents/{doc['id']}/chunks/{chunks[0]['id']}", headers=h).json()
    assert one["text"] == chunks[0]["text"]

    assert client.put(f"/documents/{doc['id']}/tags", json={"tags": ["x", "Y"]}, headers=h).json()["tags"] == ["x", "y"]
    assert client.delete(f"/documents/{doc['id']}", headers=h).status_code == 204
    assert client.get("/documents", headers=h).json() == []
    assert client.get(f"/documents/{doc['id']}", headers=h).status_code == 404


def test_markdown_is_accepted(client):
    h = register(client)
    r = upload(client, h, "notes.md", b"# Title\n\nSome markdown text.")
    assert r.status_code == 201 and r.json()["source_type"] == "md"


def test_pdf_keeps_page_numbers(client):
    h = register(client)
    pdf = pymupdf.open()
    pdf.new_page().insert_text((72, 72), "First page about glaciers.")
    pdf.new_page().insert_text((72, 72), "Second page about volcanoes.")
    r = upload(client, h, "a.pdf", pdf.tobytes(), "application/pdf")
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["page_count"] == 2 and doc["source_type"] == "pdf"
    chunks = client.get(f"/documents/{doc['id']}/chunks", headers=h).json()
    assert [c["page"] for c in chunks] == [1, 2]


def test_docx_upload(client):
    h = register(client)
    d = docx.Document()
    d.add_paragraph("A Word document paragraph about aqueducts.")
    buf = io.BytesIO()
    d.save(buf)
    r = upload(client, h, "w.docx", buf.getvalue())
    assert r.status_code == 201, r.text
    assert r.json()["source_type"] == "docx"
    chunks = client.get(f"/documents/{r.json()['id']}/chunks", headers=h).json()
    assert chunks[0]["page"] is None


def test_paste_text_source(client):
    h = register(client)
    r = client.post("/documents/text", json={"title": "My notes", "content": "Pasted note text.", "tags": ["a"]}, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["title"] == "My notes" and r.json()["tags"] == ["a"]
    assert client.post("/documents/text", json={"title": "x", "content": "   \n "}, headers=h).status_code == 400


def test_users_only_see_their_own_documents(client):
    h1, h2 = register(client), register(client)
    doc_id = upload(client, h1, "secret.txt", b"secret text here").json()["id"]
    assert client.get("/documents", headers=h2).json() == []
    assert client.get(f"/documents/{doc_id}", headers=h2).status_code == 404
    assert client.delete(f"/documents/{doc_id}", headers=h2).status_code == 404