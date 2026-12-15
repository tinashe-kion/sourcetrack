from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings
from app.validation import MAX_UPLOAD_BYTES
from tests.helpers import register


def post_file(client, headers, name, data):
    return client.post("/documents", files={"file": (name, data, "application/octet-stream")}, headers=headers)


# ---------- 401: authentication ----------
def test_no_token_is_401(client):
    for method, url in [("get", "/documents"), ("post", "/query"), ("get", "/documents/1")]:
        assert getattr(client, method)(url).status_code == 401


def test_garbage_token_is_401(client):
    assert client.get("/documents", headers={"Authorization": "Bearer not-a-real-token"}).status_code == 401


def test_expired_token_is_401(client):
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.secret_key,
        algorithm="HS256",
    )
    assert client.get("/documents", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_token_for_a_user_that_does_not_exist_is_401(client):
    ghost = jwt.encode(
        {"sub": "999999", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        settings.secret_key,
        algorithm="HS256",
    )
    assert client.get("/documents", headers={"Authorization": f"Bearer {ghost}"}).status_code == 401


# ---------- 422: malformed request bodies ----------
def test_register_rejects_short_passwords_and_missing_fields(client):
    assert client.post("/auth/register", json={"email": "a@b.co", "password": "short"}).status_code == 422
    assert client.post("/auth/register", json={"email": "a@b.co"}).status_code == 422


def test_query_body_validation(client):
    h = register(client)
    assert client.post("/query", json={}, headers=h).status_code == 422
    assert client.post("/query", json={"question": ""}, headers=h).status_code == 422
    assert client.post("/query", json={"question": "x", "top_k": 0}, headers=h).status_code == 422
    assert client.post("/query", json={"question": "x" * 2001}, headers=h).status_code == 422


def test_whitespace_only_question_is_400(client):
    h = register(client)
    r = client.post("/query", json={"question": "   "}, headers=h)
    assert r.status_code == 400 and "empty" in r.json()["detail"].lower()


# ---------- upload validation ----------
def test_unsupported_file_type_is_415(client):
    h = register(client)
    r = post_file(client, h, "malware.exe", b"abc")
    assert r.status_code == 415 and "Unsupported" in r.json()["detail"]


def test_empty_file_is_400(client):
    assert post_file(client, register(client), "empty.txt", b"").status_code == 400


def test_oversized_file_is_413(client):
    r = post_file(client, register(client), "big.txt", b"a" * (MAX_UPLOAD_BYTES + 1))
    assert r.status_code == 413


def test_corrupt_pdf_is_422(client):
    r = post_file(client, register(client), "broken.pdf", b"this is not a pdf")
    assert r.status_code == 422 and "PDF" in r.json()["detail"]


def test_corrupt_docx_is_422(client):
    assert post_file(client, register(client), "broken.docx", b"not a docx").status_code == 422


def test_missing_file_field_is_422(client):
    assert client.post("/documents", headers=register(client)).status_code == 422


def test_blank_pasted_text_is_422_or_400(client):
    h = register(client)
    assert client.post("/documents/text", json={"title": "t", "content": ""}, headers=h).status_code == 422
    assert client.post("/documents/text", json={"title": "t", "content": "  \n "}, headers=h).status_code == 400


# ---------- 404: missing or someone else's data ----------
def test_unknown_document_is_404(client):
    h = register(client)
    for method, url in [("get", "/documents/987654"), ("delete", "/documents/987654"),
                        ("get", "/documents/987654/chunks")]:
        assert getattr(client, method)(url, headers=h).status_code == 404


def test_chunk_from_a_different_document_is_404(client):
    h = register(client)
    a = post_file(client, h, "a.txt", b"alpha text").json()
    b = post_file(client, h, "b.txt", b"beta text").json()
    chunk_of_a = client.get(f"/documents/{a['id']}/chunks", headers=h).json()[0]["id"]
    assert client.get(f"/documents/{b['id']}/chunks/{chunk_of_a}", headers=h).status_code == 404


def test_other_users_cannot_read_change_or_delete_my_document(client):
    owner, intruder = register(client), register(client)
    doc_id = post_file(client, owner, "mine.txt", b"private").json()["id"]
    assert client.get(f"/documents/{doc_id}", headers=intruder).status_code == 404
    assert client.put(f"/documents/{doc_id}/tags", json={"tags": ["x"]}, headers=intruder).status_code == 404
    assert client.delete(f"/documents/{doc_id}", headers=intruder).status_code == 404
    assert client.get(f"/documents/{doc_id}", headers=owner).status_code == 200