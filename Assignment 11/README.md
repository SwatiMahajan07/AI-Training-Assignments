# Multi-Source RAG Chatbot (PDF + Confluence + CSV) with Conversation History

A local, framework-free (no LangChain/LlamaIndex) Retrieval-Augmented Generation
chatbot. Upload PDFs, Confluence HTML exports, and CSVs; ask questions in a
chat UI that remembers conversation history. Runs fully locally via
[Ollama](https://ollama.com) — no API keys, no cloud calls.

## How it works

```
Upload → Loader (per file type) → Chunker → Ollama embeddings → SQLite
Question → Ollama embeddings → cosine-similarity search (numpy) over SQLite
         → prompt = system + last N turns + retrieved chunks + question
         → Ollama chat → answer + cited sources → saved to conversation history
```

- **No orchestration framework.** Loading, chunking, embedding, storage, and
  retrieval are all plain Python (`ingest/`, `rag/`, `db.py`) so every step is
  visible and easy to explain/modify.
- **Vector search is hand-rolled**: embeddings are stored as BLOBs in SQLite;
  at query time all embeddings are loaded and ranked with numpy cosine
  similarity (`rag/vectorstore.py`). Fine for demo-scale corpora (thousands of
  chunks). Swap in FAISS/Chroma if you outgrow that.
- **Conversation history** is stored per `conversation_id` in SQLite
  (`messages` table) and the last `HISTORY_TURNS` turns are included in every
  prompt sent to the LLM, so follow-up questions ("what about the second
  one?") work.

## Setup

### 1. Install Ollama and pull models
```bash
# https://ollama.com/download
ollama pull llama3.1          # chat model
ollama pull nomic-embed-text  # embedding model
ollama serve                  # if not already running (default port 11434)
```

### 2. Create a virtual environment and install dependencies

Option A — one-shot script:
```bash
./setup.sh
source .venv/bin/activate
```

Option B — manual:
```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Run the app
```bash
uvicorn app:app --reload
```
Open http://localhost:8000

### Later sessions
You only need to create the venv once. Next time, just:
```bash
source .venv/bin/activate
uvicorn app:app --reload
```

## Usage

1. Drag/drop or click to upload files in the left sidebar:
   - **PDF** (`.pdf`) — chunked per page
   - **Confluence export** (`.html`/`.htm` single page, or `.zip` of a
     "Export space → HTML" download) — parsed with BeautifulSoup
   - **CSV** (`.csv`) — one chunk per row (`col: value | col: value`) so the
     bot can answer row-level lookups
2. Click **+ New conversation** (or just start typing — one is created for you).
3. Ask questions. Each assistant answer shows small tags for the sources it
   drew from (filename + page/section/row).
4. Switch between conversations in the sidebar — history persists (SQLite file
   at `data/chatbot.db`) across restarts.

## Configuration

Edit `config.py` (or set env vars) to change:
- `CHAT_MODEL` / `EMBED_MODEL` — which Ollama models to use
- `CHUNK_SIZE` / `CHUNK_OVERLAP` — chunking granularity for PDF/Confluence text
- `TOP_K` — how many chunks to retrieve per question
- `HISTORY_TURNS` — how many prior turns to feed back into the prompt

## Project structure

```
app.py                    FastAPI app: upload / chat / conversation endpoints
config.py                 all tunables in one place
db.py                     SQLite schema + data access (documents, chunks, conversations, messages)
ingest/
  pdf_loader.py           PDF -> per-page text
  confluence_loader.py    Confluence HTML/.zip export -> per-page text
  csv_loader.py           CSV -> per-row text
  chunker.py              generic overlapping character chunker
rag/
  embeddings.py           Ollama /api/embeddings client
  llm.py                  Ollama /api/chat client
  vectorstore.py          cosine-similarity search over stored embeddings
  pipeline.py             ties ingestion + retrieval + prompting + history together
static/                   vanilla HTML/CSS/JS chat UI
```

## Notes / possible extensions (good talking points for the assignment write-up)

- **Scaling retrieval**: swap the numpy linear scan in `vectorstore.py` for
  FAISS/Chroma/pgvector once corpora get large.
- **Chunking quality**: current chunker is character-based with boundary
  snapping; a token-aware or semantic chunker would improve retrieval
  precision on dense PDFs.
- **Re-ranking**: add a cross-encoder re-rank step after the top-k cosine
  search for higher answer quality.
- **Streaming responses**: Ollama supports `stream: true`; the UI could be
  extended to render tokens as they arrive.
- **Access control / multi-user**: currently single-user/local; conversations
  and documents aren't scoped to a user account.
