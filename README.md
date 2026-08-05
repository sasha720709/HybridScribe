# HybridScribe

Pet-project ETL pipeline and hybrid search engine.

## Layout

```
frontend/   Vite + React 18 + TypeScript + Tailwind UI
backend/    Python ETL pipeline and hybrid (BM25 + semantic) search API
```

Previously these lived on two separate branches (`frontend` and `backend`).
They are now subdirectories of `main`; both original branches are kept
untouched as a fallback.

## Running in GitHub Codespaces

Open the repo on GitHub -> **Code** -> **Codespaces** -> **Create codespace
on main**. The devcontainer installs Node, Python 3.12, the AWS and GitHub
CLIs, and Claude Code, then installs both projects' dependencies.

```bash
cd frontend && npm run dev                          # http://localhost:5173
cd backend  && uvicorn main:app --reload --port 8000
```

## Backend configuration

The backend reads these from the environment (via `python-dotenv`, so
`backend/.env` works locally; prefer Codespaces secrets in the cloud):

| Variable         | Used for                          |
| ---------------- | --------------------------------- |
| `DB_URL`         | PostgreSQL connection string      |
| `OPENAI_API_KEY` | Embeddings and semantic search    |
| `API_KEY`        | OpenAI key used by the data miner |
| `S3_BUCKET_NAME` | Article content vault             |

Web scraping in `backend/data_mining/` needs Playwright browsers, which are
not installed by default:

```bash
python -m playwright install --with-deps chromium
```
