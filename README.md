# Personal Skill Graph Builder

Monorepo: **FastAPI** backend (Postgres + pgvector, OpenAI or Ollama extraction/embeddings) and **React + TypeScript + Tailwind + React Flow** frontend.

## Prerequisites

- Python 3.11+
- Node 18+ (for the frontend)
- Docker (optional, for Postgres) or any Postgres 16 instance with the [pgvector](https://github.com/pgvector/pgvector) extension

## Database

Start Postgres with pgvector:

```bash
docker compose up -d
```

Copy environment files:

```bash
copy backend\.env.example backend\.env
```

Edit `backend\.env` to choose provider mode. The default `DATABASE_URL` matches `docker-compose.yml`.

Run migrations (from the `backend` folder):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m alembic upgrade head
```

Use `python -m alembic` (or the venv’s `python -m alembic`) instead of typing `alembic` alone. On Windows, `alembic` is only on your PATH after you activate the venv; the commands above work without activating.

If you prefer activating first:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m alembic upgrade head
```

Note the command is **`upgrade`** (not `upgrad`).

On Linux or macOS, use `source .venv/bin/activate` and `python -m alembic upgrade head`.

## Backend

Run the API with the **same virtualenv** where you ran `pip install -r requirements.txt`. If you use plain `uvicorn` or `python` from a global install, imports like `pydantic_settings` will fail.

**PowerShell (recommended — no need to activate):**

```powershell
cd backend
$env:PYTHONPATH = "."
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**After activating the venv:**

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "."
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Command Prompt (`cmd.exe`):**

```bat
cd backend
set PYTHONPATH=.
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The dev server proxies API routes to port 8000.

## Local Ollama Mode

Run fully local chat + embeddings with Ollama:

```bash
ollama serve
ollama pull llama3.1:8b-instruct
ollama pull nomic-embed-text
```

Set these in `backend/.env`:

```env
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_CHAT_MODEL=llama3.1:8b-instruct
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_DIMENSION=768
```

Notes:
- `EMBEDDING_DIMENSION` must match your embedding model output size.
- In Ollama mode, `OPENAI_API_KEY` is not required.
- If requests fail with model-not-found, pull the model first.

## Features

- **Ingest** — Paste resume text or upload PDF; skills and experiences are extracted with an LLM and stored with embeddings.
- **Graph** — Interactive skill and experience nodes with `USED_IN` and inferred `RELATED_TO` / `PREREQUISITE_OF` edges.
- **Intelligence** — Job description fit (embedding + keyword gaps) and “learn next” recommendations.
- **Export** — Download the current graph as JSON (`/export/graph.json` or the UI button).

Session identity uses the `X-Session-Key` header (stored in `localStorage` after the first successful ingest).

## Configuration

Put configuration in **`backend/.env`** (copy from `backend/.env.example`).

OpenAI mode example:

```env
AI_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

The app loads that file from the backend folder **no matter which directory you start uvicorn from**. After editing `.env`, **restart the API** so settings reload.

| Variable | Purpose |
|----------|---------|
| `AI_PROVIDER` | `openai` or `ollama` |
| `OPENAI_API_KEY` | Required only when `AI_PROVIDER=openai` |
| `OPENAI_BASE_URL` | Optional compatible API base URL |
| `EXTRACTION_MODEL` | Chat model used in OpenAI mode |
| `EMBEDDING_MODEL` | Embedding model used in OpenAI mode |
| `OLLAMA_BASE_URL` | Ollama OpenAI-compatible endpoint |
| `OLLAMA_CHAT_MODEL` | Chat model used in Ollama mode |
| `OLLAMA_EMBEDDING_MODEL` | Embedding model used in Ollama mode |
| `EMBEDDING_DIMENSION` | Must match selected embedding model output dimension |
| `ENABLE_OPENAI_FALLBACK` | Optional fallback toggle for hybrid provider behavior |
| `PROMPT_VERSION` | Logged in `/health` and ingestion runs |
