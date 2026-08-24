# Swagger Doc Generator

Takes a Swagger 2.0 / OpenAPI 3.x JSON spec and generates, per endpoint, using an LLM (Groq):

- A plain-English **summary**
- Required/optional **headers** (including inferred auth headers)
- A realistic **sample request**
- A realistic **sample response**
- Plausible **error scenarios** (4xx/5xx)

Includes a minimal single-page frontend for trying it out without needing Postman/curl.

## How it works

1. Upload a spec (`POST /spec/upload`) → it's parsed and normalized (Swagger 2.0 and OpenAPI 3.x
   both supported, including local `$ref` resolution), then held in an **in-memory cache** for
   `CACHE_TTL_MINUTES` (default 30) and returned to you as a `spec_id`.
2. List endpoints for that spec (`GET /spec/{spec_id}/endpoints`).
3. Generate docs for one endpoint at a time (`POST /generate`), which builds a structured prompt
   from the parsed endpoint data and calls Groq to produce the JSON documentation.

This is intentionally **stateless beyond the short-lived cache** — nothing is written to disk or a
database. Restarting the server clears everything; that's expected.

## Requirements

- Python 3.10+
- A Groq API key — free at https://console.groq.com/keys

## Setup

Run these once, from the project root:

```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate       # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your local config
cp .env.example .env
```

Then open `.env` and set `GROQ_API_KEY` to your key. Every other value has a working
default — see [Configuration](#configuration-env).

`.env` is gitignored because it holds a real API key; `.env.example` is the version that
gets committed. If you add a new setting, add it to both.

## Run

```bash
source venv/bin/activate       # if not already active
python -m app.main
```

Or directly via uvicorn, which is handy when you want to override the port:

```bash
uvicorn app.main:app --reload --port 9151
```

Then open:

- Frontend: http://localhost:9151/
- API docs (Swagger UI): http://localhost:9151/docs

Two things to know when running:

- **Run from the project root.** The static frontend is mounted from a relative path
  (`static/`), so starting the server from another directory fails immediately with
  `RuntimeError: Directory 'static' does not exist`.
- **Restart on config changes.** `--reload` picks up changes to files under `app/`, but
  `.env` is read once at import time and the Groq client is cached in a module-level
  global. After editing `.env`, stop the process (Ctrl+C) and start it again.

Uploaded specs live in memory only, so **a restart clears them** — re-upload the spec
before calling `/generate` again, or you'll get a 404 for an unknown `spec_id`.

## API Reference

### `POST /spec/upload`
Accepts either:
- multipart file upload, field name `file`, **or**
- raw JSON body (`Content-Type: application/json`)

Returns `spec_id`, spec title/version, and the list of discovered endpoints.

### `GET /spec/{spec_id}/endpoints`
Returns the endpoint list for a previously uploaded spec (404 if expired/unknown).

### `POST /generate`
Body:
```json
{ "spec_id": "...", "path": "/users/{id}", "method": "GET" }
```
Returns the generated documentation JSON:
```json
{
  "path": "/users/{id}",
  "method": "GET",
  "summary": "...",
  "headers": { "required": [...], "optional": [...] },
  "sample_request": {...} | null,
  "sample_response": { "status": 200, "body": {...} },
  "error_scenarios": [ { "status": 404, "reason": "...", "body": {...} } ]
}
```

### `GET /health`
Basic liveness check.

## Configuration (`.env`)

| Variable | Default | Description |
|---|---|---|
| `GROQ_API_KEY` | — | **Required.** Your Groq API key |
| `GROQ_MODEL` | `qwen/qwen3.6-27b` | Groq model used for generation |
| `GROQ_REASONING_EFFORT` | `none` | Reasoning budget. **Model-specific — see below.** Blank omits the parameter |
| `GROQ_TEMPERATURE` | `0.3` | Sampling temperature |
| `CACHE_TTL_MINUTES` | `30` | How long an uploaded spec stays cached in memory |
| `HOST` | `127.0.0.1` | Interface the server binds to |
| `PORT` | `9151` | Port the server listens on |

### Changing the model

`GROQ_REASONING_EFFORT` must match whichever model you set, because reasoning models
spend their completion budget on thinking tokens before answering — which truncates the
JSON body and makes Groq's JSON-mode validator reject the response.

| Model family | Set `GROQ_REASONING_EFFORT` to |
|---|---|
| `qwen/qwen3.*` | `none` |
| `openai/gpt-oss-*` | `low`, `medium`, or `high` (it rejects `none`) |
| Non-reasoning models | leave blank |

Run `curl -H "Authorization: Bearer $GROQ_API_KEY" https://api.groq.com/openai/v1/models`
to see what your account can actually use.

## Tests

`pytest` is not in `requirements.txt` (it's a dev-only dependency), so install it first:

```bash
source venv/bin/activate
pip install pytest httpx
pytest tests/ -v
```

Tests mock the Groq call, so no API key is needed to run them.

## Troubleshooting

**`TypeError: Client.__init__() got an unexpected keyword argument 'proxies'`**
An old `groq` release calling into httpx ≥ 0.28, which removed the `proxies` argument.
Fix with `pip install -r requirements.txt` — the pinned `groq` version is compatible.

**`400 ... json_validate_failed` with an empty `failed_generation`**
The model used its token budget on reasoning and never finished the JSON. Set
`GROQ_REASONING_EFFORT` correctly for your model (see [above](#changing-the-model)) and
restart the server.

**`404 spec_id not found or expired`**
The cache is in-memory and TTL-bound. Re-upload the spec — this also happens after any
server restart, and after `CACHE_TTL_MINUTES` has elapsed.

**`RuntimeError: GROQ_API_KEY is not set`**
No `.env`, or the key is missing from it. Copy `.env.example` to `.env` and fill it in.

**`RuntimeError: Directory 'static' does not exist` on startup**
The server was started from a directory other than the project root. `cd` there first.

## Notes / Known Limitations

- **Local `$ref` only** — remote/external `$ref` pointers (e.g. to another file or URL) are not
  resolved; they'll appear as `{"$unresolved_ref": "..."}` in the parsed schema and passed as-is
  to the LLM.
- **In-memory cache, single process** — if you run multiple uvicorn workers, an uploaded spec may
  not be visible across workers (each worker has its own memory). Fine for local/dev use; for
  multi-worker production deployment you'd want to swap `app/services/cache.py` for something
  shared (Redis, etc.) — the interface (`put`/`get`) is intentionally small to make that a
  contained change.
- **No auth on the API itself** — add your own auth middleware / API gateway if exposing this
  beyond localhost.
