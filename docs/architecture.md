# Architecture

This document describes how the Streamlit document Q&A app becomes a web application with a React frontend and a FastAPI backend, while keeping the existing RAG code.

Related: [database design](database.md) and [API contracts](api.md).

## Overview

```mermaid
flowchart LR
    B[Browser: React] -->|HTTPS, /api/v1| A[FastAPI]
    A --> P[(PostgreSQL)]
    A --> F[File storage]
    A -->|filtered search| C[(ChromaDB server)]
    A -->|question and passages| G[Gemini]
    W[Worker] -->|takes jobs| P
    W --> F
    W -->|writes chunks| C
    A -.uses.-> R[rag_engine package]
    W -.uses.-> R
    S[Streamlit app] -.uses.-> R
```

| Process | Job |
|---|---|
| API | Handles requests, checks permissions, searches, streams answers |
| Worker | Reads, chunks and embeds uploaded files |
| ChromaDB server | Holds the vectors |
| PostgreSQL | Holds everything else, including the job queue |

ChromaDB runs as its own server because its file-based mode is not safe when two processes, here the API and the worker, use the same folder.

## Folder structure

```text
document-qa-rag/
├── app.py                     Streamlit app, kept for comparison
├── rag_engine/                The RAG code, shared by all apps
│   ├── document_parser.py       from ingestion/loader.py, cleaner.py, upload.py
│   ├── chunking_service.py      from ingestion/chunker.py, indexer.py
│   ├── embedding_service.py     from retrieval/embeddings.py
│   ├── vector_store/            from retrieval/vector_store.py
│   │   ├── base.py                interface for every provider
│   │   └── chroma.py
│   ├── keyword_search.py        new, for exact codes and names
│   ├── retrieval_service.py     from retrieval/retriever.py
│   ├── reranking_service.py     from retrieval/reranker.py
│   ├── generation_service.py    from generation/
│   ├── citation_service.py      new, checks cited sources
│   └── rag_pipeline.py          from services/rag_service.py
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── worker.py
│   │   ├── api/v1/              one route file per module, no business logic
│   │   ├── schemas/             request and response models
│   │   ├── services/            business rules and permission checks
│   │   ├── db/                  SQLAlchemy models and sessions
│   │   └── core/                config, security, errors, logging
│   ├── alembic/
│   └── tests/
├── frontend/
│   └── src/
│       ├── api/                 Axios client and TanStack Query hooks
│       ├── components/          shared layout and UI components
│       ├── features/            one folder per module
│       └── routes/
├── tests/                     RAG engine tests
├── deploy/                    Dockerfiles, Compose, Nginx
└── docs/
```

The RAG code moves into `rag_engine/` rather than being copied, so there is one version of it. The Streamlit imports are updated in the same step, and the existing tests must pass before anything else is built on top. Streamlit keeps its own index in `storage/chroma_db`; the new application uses a separate one.

## Asking a question

1. Check the user's access token and rate limit.
2. Work out which collections the user may search.
3. Search by meaning and by keyword, **with the permission filter inside both searches**.
4. Merge both result lists and rerank them.
5. Check the resulting documents against PostgreSQL again: still present, processed and permitted.
6. If nothing relevant is left, answer "not found" without calling Gemini.
7. Send the sources to the browser, then stream the answer.
8. Keep only citations that match a passage that was really sent to Gemini.
9. Save the answer, its sources, the outcome and the timings.

Step 5 is needed because ChromaDB can briefly lag behind PostgreSQL, for example just after a document is deleted or moved. PostgreSQL always decides.

For follow-up questions, the previous question is included in the search and recent messages are included in the prompt. This avoids a second Gemini call to rewrite the question.

If Gemini fails, the user sees the retrieved passages, clearly labelled as passages and not as an answer. The reason (busy, quota or timeout) is shown and logged.

Document text is given to Gemini as reference material, separate from the instructions. This lowers the risk from instructions hidden in a document but does not remove it, so the model gets no tools and no data beyond the permitted passages.

## Uploading a document

1. Check permission, size, extension and actual file content.
2. Save the file under a random name, and create the `documents` and job rows together.
3. The worker takes the job, extracts the text, splits it, embeds it and writes the chunks.
4. The document becomes `processed`, or `failed` with a readable reason.

The worker takes jobs with `SELECT ... FOR UPDATE SKIP LOCKED`. A job has a time-limited lease, so if the worker crashes another run picks it up, up to 3 attempts. When reprocessing, the old chunks stay searchable until the new ones are ready.

PDFs keep page numbers. DOCX, TXT and CSV have no reliable pages, so their citations show the filename and excerpt without a page number. Scanned PDFs without text fail with a clear message.

## Permissions

| Action | Admin | Manager | User |
|---|---|---|---|
| Ask questions | All documents | Permitted collections | Permitted collections |
| View documents | All | Permitted collections | Permitted collections |
| Upload, move, reprocess, delete documents | All | Collections they manage | No |
| Create collections | Yes | Yes | No |
| Edit, delete, share collections | All | Collections they manage | No |
| Manage users and roles | Yes | No | No |
| View analytics | All | Collections they manage | No |
| Change settings | Yes | No | No |

A role says what someone can do; `collection_members` says where. Both are checked in the backend services, not in the routes or the frontend. The frontend hides what a user cannot do, but only for convenience. Conversations are private, including from admins.

The app serves one organisation. There is no multi-tenant support, because nothing in the current project needs it.

## Sign-in and security

- **Passwords:** hashed with Argon2id, at least 12 characters.
- **Access token:** a JWT valid for 15 minutes, kept in browser memory only. The user's status and role are read from the database on each request, so deactivation works immediately.
- **Refresh token:** random, valid for 7 days, in an `HttpOnly`, `SameSite=Strict` cookie. It is replaced on each use; reusing an old one signs out that whole session.
- **First admin:** created with a `SETUP_TOKEN` from `.env`, so a stranger cannot claim a new installation. After that only admins add users.
- **Files:** stored outside any web folder and served only through permission-checked endpoints.
- **Secrets:** API keys stay in `.env`. The settings page shows only whether a key is configured.
- **Rate limits:** on sign-in, chat and upload. Counters are kept in memory, which is correct for one API process; running several needs Redis.

## Settings that need a re-index

Temperature, Top K, the relevance threshold, hybrid search and reranking apply immediately. Changing the embedding model, chunk size or overlap needs every document processed again. The new index is built alongside the old one, and the app switches over only when it is complete.

## Language support and search models

The new application supports English, Hindi and Hinglish, using these models. All of them run locally.

| Part | Streamlit app today | New application |
|---|---|---|
| Embeddings | `all-MiniLM-L6-v2` | `intfloat/multilingual-e5-small` (also 384 dimensions) |
| Reranker | `ms-marco-MiniLM-L-6-v2` | `mmarco-mMiniLMv2-L12-H384-v1` |
| Search | By meaning | By meaning and by keyword |
| Chunks | Every 500 characters | Whole sentences, up to about 500 characters |

We compared them on the sample PDF with 17 questions that have a known answer and 5 unrelated ones. A question counts as correct when the right passage is in the top three **and** scores above the existing cut-off of -2, so the user would really see it.

| Questions | Today | New |
|---|---|---|
| English | 4 of 5 | 4 of 5 |
| Hinglish | 0 of 5 | 3 of 5 |
| Hindi | 0 of 4 | 4 of 4 |
| Codes such as DOC001 | 2 of 3 | 3 of 3 |
| **Total** | **6 of 17** | **14 of 17** |
| Unrelated questions correctly rejected | 5 of 5 | 5 of 5 |

This is a small test on one four-page document, so it shows direction, not expected accuracy. A larger evaluation set should be built from real documents, and the cut-off should be tuned on it.

`paraphrase-multilingual-MiniLM-L12-v2` had the same total. We chose E5 because it reads up to 512 tokens at once instead of 128, which matters for Hindi text.

**Known limits**

- Informal Hinglish still fails sometimes, for example "toota hua saman mila to kya kare?".
- The new reranker is slower: about 1.5 seconds for 10 passages on the development laptop, against 0.65 seconds for the current one.
- Embedding runs at about 7 chunks a second on that laptop, so a 141-chunk document takes about 20 seconds in the background.
- E5 needs `query: ` before questions and `passage: ` before document text. `embedding_service.py` adds these.

## Decisions

| Decision | Reason |
|---|---|
| No LangChain or LangGraph | The project does not use them, and the pipeline is short and clear without them |
| Job queue in PostgreSQL, no Redis | One less service to run; enough for one organisation |
| ChromaDB first | Pinecone and Weaviate fit the same interface, but need accounts before they can be tested. Until then the settings page shows them as unavailable |
| Server-sent events for chat | Text flows one way, so WebSockets add complexity without a benefit |
| PostgreSQL 18 | Version 13 no longer gets updates |

## Local setup

PostgreSQL 13 already uses port 5432 on the development computer, and version 18 is configured for the same port. Version 18 therefore runs on **5433**, and version 13 is left alone.

| Service | Port |
|---|---|
| PostgreSQL 18 | 5433 |
| FastAPI | 8000 |
| ChromaDB server | 8001 |
| React (Vite) | 5173 |
| Streamlit | 8501 |

## Build order

1. Create `rag_engine/`; the existing tests and Streamlit must still work.
2. Backend base: configuration, database, migrations, sign-in and roles.
3. Collections and documents, with the worker.
4. Chat with permission-filtered search.
5. Analytics, settings and dashboard.
6. Frontend, in the same order.
7. End-to-end tests, Docker and deployment guide.

Permission tests are written together with each module. The most important one checks that a user can never retrieve, preview or be shown a passage from a collection they cannot access.
