import uuid

from tests.helpers import register


def test_register_and_login(client):
    email = f"{uuid.uuid4().hex}@example.com"
    r = client.post("/auth/register", json={"email": email, "password": "password123"})
    assert r.status_code == 201
    assert r.json()["token_type"] == "bearer"
    ok = client.post("/auth/login", json={"email": email, "password": "password123"})
    assert ok.status_code == 200 and ok.json()["access_token"]
    bad = client.post("/auth/login", json={"email": email, "password": "wrong-password"})
    assert bad.status_code == 401


def test_duplicate_email_is_rejected(client):
    email = f"{uuid.uuid4().hex}@example.com"
    assert client.post("/auth/register", json={"email": email, "password": "password123"}).status_code == 201
    assert client.post("/auth/register", json={"email": email.upper(), "password": "password123"}).status_code == 409


def test_documents_require_a_token(client):
    assert client.get("/documents").status_code == 401
    assert client.get("/documents", headers=register(client)).status_code == 200