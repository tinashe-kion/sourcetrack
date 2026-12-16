import os
import tempfile
import json
import re

# Must be set BEFORE the app is imported, so tests never touch your real dev.db
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db"
)

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture(autouse=True)
def fake_deepseek(monkeypatch):
    def fake(prompt):
        m = re.search(r'<chunk chunk_id="(\d+)"[^>]*>\n(.*?)\n</chunk>', prompt, re.DOTALL)
        return json.dumps(
            {
                "supported": True,
                "answer": "Answer from the sources [1].",
                "citations": [{"marker": 1, "chunk_id": int(m.group(1)), "quote": m.group(2)}],
                "refusal_reason": None,
            }
        )

    monkeypatch.setattr("app.ai.pipeline.call_model", fake)