# SourceTrack backend (FastAPI)

## Run it locally (no Postgres needed)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:  .venv\Scripts\Activate.ps1
# macOS / Linux:       source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Health check: http://localhost:8000/health
- Interactive API docs: http://localhost:8000/docs

By default the backend uses a local SQLite file (`backend/dev.db`, gitignored).
To use Postgres instead, set `DATABASE_URL` (see `.env.example` and `docker-compose.yml`).

## Run the tests

```bash
cd backend
pytest -q
```
