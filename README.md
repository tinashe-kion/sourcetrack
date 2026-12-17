# SourceTrack

## Run everything with one command

```bash
python3 main.py
```

The first run makes a Python 3.12 virtual environment, installs the packages, starts PostgreSQL
(Postgres.app on a Mac), the backend, the MCP server and the frontend, then opens
http://localhost:5173. Sign in with **Use the demo account** to see three sample sources.
Put your DeepSeek key in `.env` (`DEEPSEEK_API_KEY=...`) to turn on the AI features.
Press Ctrl+C to stop everything. See `docs/architecture.md` for how it all fits together.

Run the tests: `cd backend && ../.venv/bin/python -m pytest`

## Monorepo Structure

- `frontend/` — Vue app (Person 1)
- `backend/` — FastAPI server (Person 2)
- `backend/db/` — Database schema & migrations (Person 3)
- `mcp-server/` — MCP Server (Person 3)
- `ai/` — DeepSeek pipeline (Person 4)
- `skills/` — AI Skills (Person 4)
- `agent/` — Agent SDK (Person 5)
- `docs/` — API contracts, citation format, exam notes (Shared)

## Daily Git Workflow

1. **Start from an up-to-date `main`:**
   ```bash
   git switch main
   git pull

   ```

Create a branch for ONE task:
Bash
git switch -c feature/your-task-name

Work and commit often in small steps:
Bash
git add .
git commit -m "Describe what you changed"

Push your branch:
Bash
git push -u origin feature/your-task-name

Open a Pull Request on GitHub: Fill out the PR template and write Closes #<issue-number>.
Review & Merge: Once your reviewer approves, click Squash and merge and delete your branch.

Team Rules
Never push to main. Always use a branch (feature/..., fix/..., docs/...) and a PR.
One task per branch. Keep PRs under ~300 lines so they can be reviewed in 10 minutes.
Pull main before starting anything new.
Review PRs within 24 hours.
The PR author merges after getting 1 approval using Squash and merge.
Shared files need extra care. Edits to docs/, backend/db/, or docker-compose.yml require approval from affected owners.
No secrets in Git, ever. Put real API keys in .env (which is gitignored), never .env.example.
