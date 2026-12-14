import uuid


def register(client, password: str = "password123") -> dict:
    """Create a brand-new user and return its Authorization header."""
    email = f"{uuid.uuid4().hex}@example.com"
    r = client.post("/auth/register", json={"email": email, "password": password})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}