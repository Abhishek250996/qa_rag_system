# Enterprise RAG

Ask questions about your company's documents and get answers that cite the exact file, page and passage. Every person can only search and open the documents they have access to.

## What it does

- **Documents:** upload PDF, Word, CSV and text files. A background worker reads and indexes them.
- **Collections:** group documents, and choose who may view or manage each group.
- **Chat:** answers appear as they are written. Click a number such as [1] to open its source. If the documents do not contain the answer, the app says so.
- **Search:** combines meaning and exact words, in English and Hindi, then re-ranks the results.
- **Roles:** admin, manager and user, checked by the backend on every request.
- **Analytics and settings:** usage, response times, feedback, search options and re-indexing.

Scanned PDFs without a text layer cannot be read: there is no OCR.

## Built with

| Part | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, TanStack Query |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Data | PostgreSQL, ChromaDB |
| Search | multilingual-e5-small embeddings, keyword search, cross-encoder re-ranking |
| Answers | Google Gemini |
| Tests | pytest, Vitest, Playwright |

## How it fits together

```text
Browser ── React app
   │ /api
FastAPI ──────────── PostgreSQL   users, access rules, documents, chats, job queue
   │   └──────────── ChromaDB     document passages and their vectors
   │   └──────────── Gemini       writes the answer from the passages found
   │
Worker ───────────── reads and indexes uploaded files
```

The search models run on this computer. The question, the passages found and recent messages of the conversation are sent to Google Gemini.

| Folder | Contents |
|---|---|
| `frontend` | React app |
| `backend` | API, worker and database migrations |
| `rag_engine` | Reading, splitting, searching and answering; shared by both apps |
| `app.py` | The original Streamlit app |
| `docs` | [Architecture](docs/architecture.md), [database](docs/database.md) and [API](docs/api.md) |
| `storage` | Uploaded files and the search index (not in Git) |

## Set up

You need Python 3.14, Node.js 22.12 or later, PostgreSQL 13 or later, and a [Gemini API key](https://aistudio.google.com).

Run these in PowerShell.

1. Download the project and install the Python packages:

   ```powershell
   git clone https://github.com/Abhishek250996/qa_rag_system.git
   cd qa_rag_system
   python -m venv .venv
   .venv\Scripts\python -m pip install -r backend\requirements.txt -c backend\constraints.txt
   ```

2. Create the database. Change the version and port if yours differ:

   ```powershell
   & "C:\Program Files\PostgreSQL\19\bin\psql.exe" -p 5433 -U postgres
   ```

   ```sql
   CREATE ROLE ragapp LOGIN;
   \password ragapp
   CREATE DATABASE ragapp OWNER ragapp;
   \q
   ```

3. Copy the example settings, then open `.env` and fill them in. Never commit this file.

   ```powershell
   Copy-Item .env.example .env
   ```

4. Create the tables and install the frontend:

   ```powershell
   cd backend
   ..\.venv\Scripts\python -m alembic upgrade head
   cd ..\frontend
   npm ci
   ```

## Run

PostgreSQL must be running. Then open four terminals:

| Folder | Command |
|---|---|
| Project | `.venv\Scripts\chroma run --path storage\chroma_server --host 127.0.0.1 --port 8001` |
| `backend` | `..\.venv\Scripts\python -m uvicorn app.main:app --port 8000` |
| `backend` | `..\.venv\Scripts\python -m app.worker` |
| `frontend` | `npm run dev` |

Open <http://localhost:5173>. On the first visit, create the administrator with the `SETUP_TOKEN` from `.env`. The first start downloads about 1 GB of language models.

The original Streamlit app needs none of these. Run it with `.venv\Scripts\streamlit run app.py`.

## Test

| What | Where to find the command |
|---|---|
| Backend and RAG engine | [backend/README.md](backend/README.md#tests) |
| Frontend, and the whole system in a browser | [frontend/README.md](frontend/README.md#check) |

## Before you deploy

**Must do**

- Never make the ChromaDB port (8001) or PostgreSQL reachable from the internet. ChromaDB has no password and [a known flaw](backend/README.md#running) that lets anyone who can reach it run code.
- Use HTTPS, and set `ENVIRONMENT=production`. Sign-in cookies then only work over HTTPS, and `/docs` is switched off.
- Make a new `JWT_SECRET` and `SETUP_TOKEN` for the server. Create the first administrator right after going live.
- Run **one** API process. Request limits are counted in its memory. The worker is a separate process.
- Run `alembic upgrade head` before starting a new version.

**Web server in front of the app**

- Serve `frontend/dist` (made by `npm run build`), and return `index.html` for addresses that are not files.
- Forward `/api` to the API on the same domain, with buffering off, so answers appear as they are written.
- Allow request bodies as large as your uploads. The app accepts 20 files at a time, each up to 50 MB. An admin can raise that in Settings, up to `MAX_UPLOAD_MB` in `.env` (100 by default).
- Pass on the visitor's address, and start uvicorn with `--forwarded-allow-ips` set to the web server's address. Otherwise all visitors share one sign-in limit.
- Send these headers with the page: `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` and `Strict-Transport-Security: max-age=31536000`. The build already contains a content security policy.

**Keep it running**

- Back up PostgreSQL and the uploads folder in `storage` together. The search index can be rebuilt from them.
- Use a paid Gemini plan. The free one allows only a few requests a day.

## Known limits

- An access token stays valid for up to 15 minutes after a password change.
- Each email address can try to sign in 10 times in 5 minutes, then has to wait. Someone else can use up those tries on purpose.
- When someone loses access to a document, earlier answers stay in their chats. The quoted passages are hidden.
- Search slows down as passages are added. With 24,000 passages it took at most 0.7 seconds, before re-ranking and Gemini.
