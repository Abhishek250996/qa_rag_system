# API contracts

Base path: `/api/v1`. Swagger is served at `/docs` in development and switched off in production.

## Common rules

- **Authentication:** `Authorization: Bearer <access token>` on everything except login, refresh, first-admin setup and health checks.
- **Lists:** `?page=1&page_size=20` (maximum 100), returning `{ "items": [], "total": 0, "page": 1, "page_size": 20 }`.
- **Errors:** always `{ "error": { "code": "document_not_found", "message": "...", "fields": {} } }`.
- **Hidden items:** something that exists but that the caller may not see returns `404`, not `403`, so IDs cannot be probed.

| Status | Meaning |
|---|---|
| 400 | Request understood but not allowed in this state |
| 401 | Not signed in, or the token expired |
| 403 | Signed in, but the role does not allow the action |
| 404 | Not found, or not visible to the caller |
| 409 | Conflict, such as a duplicate name |
| 413 / 415 | File too large / file type not allowed |
| 422 | Validation failed; details are in `fields` |
| 429 | Too many requests |

## Endpoints

"Members" means users with a `collection_members` row for that collection. Admins pass every check.

### Authentication

| Endpoint | Who | Notes |
|---|---|---|
| `GET /auth/setup-status` | Anyone | Tells the login page whether the first admin still has to be created |
| `POST /auth/register` | Anyone, once | Creates the first admin. Needs `SETUP_TOKEN` from the server's `.env`; returns 403 once any user exists |
| `POST /auth/login` | Anyone | Returns an access token and sets the refresh cookie. Rate limited |
| `POST /auth/refresh` | Refresh cookie | Replaces the refresh token on every use |
| `POST /auth/logout` | Signed in | Revokes the refresh token |
| `GET /auth/me` | Signed in | Profile, role and permission codes |
| `PUT /auth/me/password` | Signed in | Needs the current password; signs out other sessions |

### Dashboard

| Endpoint | Who | Notes |
|---|---|---|
| `GET /dashboard/overview` | Signed in | Counts only what the caller can see; the user count is admin only |
| `GET /dashboard/activity` | Signed in | Limited to visible documents; user events are admin only |
| `GET /dashboard/system-status` | Signed in | Live checks of the API, database, vector store, worker and Gemini configuration |

### Documents

| Endpoint | Who | Notes |
|---|---|---|
| `POST /documents/upload` | Admin, or manager with manage access | Multipart, several files, optional `collection_id`. Returns 202 with a result for each file |
| `GET /documents` | Signed in | Filters: `search`, `collection_id`, `status`, `sort` |
| `GET /documents/{id}` | Viewers | Includes the ingestion error, if any |
| `PATCH /documents/{id}` | Manage access to both collections | Moves it to another collection or removes it from one |
| `DELETE /documents/{id}` | Manage access | Disappears from search at once; vectors are cleaned up by a job |
| `POST /documents/{id}/reprocess` | Manage access | 409 if already queued or running |
| `GET /documents/{id}/preview` | Viewers | PDF as is; other formats as extracted text |
| `GET /documents/{id}/download` | Viewers | The original file |

### Collections

| Endpoint | Who | Notes |
|---|---|---|
| `POST /collections` | Admin, manager | The creator gets manage access |
| `GET /collections` | Signed in | Visible collections with document counts; `search` |
| `GET /collections/{id}` | Members | |
| `PUT /collections/{id}` | Manage access | |
| `DELETE /collections/{id}` | Manage access | 409 while it still has documents |
| `GET /collections/{id}/members` | Manage access | |
| `PUT /collections/{id}/members` | Manage access | Replaces the member list |

### Chat

| Endpoint | Who | Notes |
|---|---|---|
| `POST /chat/ask` | Signed in | Streams by default; `"stream": false` returns JSON. Rate limited |
| `GET /chat/conversations` | Owner | |
| `GET /chat/conversations/{id}` | Owner | Hides excerpts from documents the owner can no longer see |
| `DELETE /chat/conversations/{id}` | Owner | |
| `POST /chat/feedback` | Owner | Up or down, with an optional comment; can be changed |

`POST /chat/ask` takes `question` (1 to 2,000 characters), an optional `conversation_id` and optional `collection_ids` to narrow the search. The stream uses server-sent events:

| Event | Data |
|---|---|
| `start` | `conversation_id`, `message_id` |
| `sources` | Retrieved passages, sent before the answer starts |
| `token` | The next piece of the answer |
| `done` | `outcome` and the numbers of the sources actually cited |
| `error` | `code` and `message`, for example `llm_busy` or `llm_quota` |

### Users

| Endpoint | Who | Notes |
|---|---|---|
| `POST /users` | Admin | Sets a temporary password that must be changed at first sign-in |
| `GET /users` | Admin | Filters: `search`, `role`, `status` |
| `PUT /users/{id}` | Admin | |
| `DELETE /users/{id}` | Admin | Soft delete; signs the user out everywhere |
| `PUT /users/{id}/permissions` | Admin | Sets the role and collection access |
| `GET /users/lookup` | Admin, manager | Name and email search, for sharing a collection |

The last active admin cannot be deleted, deactivated or given a lower role.

### Analytics

All take `from` and `to` dates (maximum 366 days). Admins see everything; managers see collections they manage.

| Endpoint | Returns |
|---|---|
| `GET /analytics/overview` | KPI cards |
| `GET /analytics/queries` | Queries per day and query outcomes |
| `GET /analytics/usage` | Most used collections and user activity (user activity is admin only) |
| `GET /analytics/retrieval` | Success rate over time and ingestion statistics |

### Settings

| Endpoint | Who | Notes |
|---|---|---|
| `GET /settings` | Admin | API keys appear only as `"configured": true` or `false` |
| `PUT /settings` | Admin | Validated as a whole; the response says if a re-index is needed |
| `POST /settings/reindex` | Admin | Queues every document |

### Health

`GET /health/live` says the process is up. `GET /health/ready` also checks PostgreSQL and the vector store. Neither needs a sign-in or reveals details.
