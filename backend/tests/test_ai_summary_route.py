import json
import re

import pytest
from sqlalchemy import delete

from app.database import SessionLocal
from app.models import Chunk
from tests.helpers import register


@pytest.fixture(autouse=True)
def fake_summary_model(monkeypatch):
    def fake(prompt):
        if "<parts>" in prompt:
            return json.dumps({"summary": "Combined summary."})
        m = re.search(r'<chunk chunk_id="(\d+)"[^>]*>\n(.*?)\n</chunk>', prompt, re.DOTALL)
        finding = {"statement": "First finding", "chunk_id": int(m.group(1)), "quote": m.group(2)}
        return json.dumps({"summary": "A short summary.", "findings": [finding]})

    monkeypatch.setattr("app.ai.summarize.call_summary_model", fake)


def upload_txt(client, headers, name, text):
    r = client.post("/documents", files={"file": (name, text.encode(), "text/plain")}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_summary_has_a_finding_that_points_at_the_source(client):
    h = register(client)
    doc = upload_txt(client, h, "geo.txt", "The capital of Lesotho is Maseru.")
    r = client.get(f"/documents/{doc['id']}/summary", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["doc_id"] == doc["id"]
    assert body["summary"] == "A short summary."
    cit = body["key_findings"][0]["citations"][0]
    full = client.get(f"/documents/{doc['id']}", headers=h).json()["full_text"]
    assert full[cit["start_offset"]:cit["end_offset"]] == "The capital of Lesotho is Maseru."


def test_summary_needs_login(client):
    assert client.get("/documents/1/summary").status_code == 401


def test_summary_of_someone_elses_document_is_404(client):
    owner, other = register(client), register(client)
    doc = upload_txt(client, owner, "private.txt", "The vault code is swordfish.")
    assert client.get(f"/documents/{doc['id']}/summary", headers=other).status_code == 404


def test_summary_of_missing_document_is_404(client):
    h = register(client)
    assert client.get("/documents/999999/summary", headers=h).status_code == 404


def test_summary_of_document_without_chunks(client):
    h = register(client)
    doc = upload_txt(client, h, "empty.txt", "Some text that will lose its chunks.")
    with SessionLocal() as db:
        db.execute(delete(Chunk).where(Chunk.document_id == doc["id"]))
        db.commit()
    r = client.get(f"/documents/{doc['id']}/summary", headers=h)
    assert r.status_code == 200
    assert r.json()["key_findings"] == []
    assert r.json()["summary"]


def test_model_failure_returns_502(client, monkeypatch):
    def broken(prompt):
        raise RuntimeError("model down")

    monkeypatch.setattr("app.ai.summarize.call_summary_model", broken)
    h = register(client)
    doc = upload_txt(client, h, "geo.txt", "The capital of Lesotho is Maseru.")
    assert client.get(f"/documents/{doc['id']}/summary", headers=h).status_code == 502