# Local RAG with Ollama

Ask questions about your own PDFs/DOCX/TXT files using a fully local LLM
(via [Ollama](https://ollama.com)) — no cloud API, no framework like
LangChain. Built with plain Python so every step of the RAG pipeline is
visible and explainable.

## What is RAG?

Retrieval-Augmented Generation answers questions by first *retrieving*
relevant snippets from your own documents, then *feeding those snippets
to an LLM* as context so it answers grounded in your data instead of
guessing from what it memorized during training.

There are two pipelines:

**1. Indexing** (done once per document, when you click "Process documents")
```
Documents  ->  Load & chunk text  ->  Embed each chunk  ->  Store vectors
```

**2. Querying** (done every time you ask a question)
```
Your question  ->  Embed question  ->  Retrieve top-k similar chunks
              ->  Build a prompt with those chunks as context
              ->  Ollama LLM generates the answer
```

## Project structure

```
local-rag/
├── app.py           # Streamlit UI (upload, process, chat)
├── rag_engine.py     # Core RAG logic (loading, chunking, embedding, retrieval)
├── requirements.txt
├── data/             # Saved vector index (created automatically)
└── README.md
```

## How each piece works (`rag_engine.py`)

| Class            | Responsibility                                                        |
|-------------------|-------------------------------------------------------------------------|
| `DocumentLoader`  | Extracts raw text from PDF (`pypdf`), DOCX (`python-docx`), or TXT/MD  |
| `TextChunker`     | Splits text into overlapping ~500-word chunks so context isn't lost at boundaries |
| `OllamaEmbedder`  | Calls Ollama's `/api/embeddings` to turn text into a vector             |
| `VectorStore`     | Stores chunk vectors in a numpy array; retrieves by cosine similarity  |
| `RAGPipeline`     | Orchestrates indexing (`index_file`) and querying (`ask`)              |

No vector database (Chroma/FAISS/Pinecone) is used — retrieval is a plain
numpy cosine-similarity search over an in-memory matrix. This is
intentionally simple and is fast enough for a personal document
collection (thousands of chunks). The index is pickled to
`data/vector_store.pkl` so you don't have to re-embed on every restart.

## Prerequisites

1. **Install Ollama**: https://ollama.com/download
2. **Pull the two models this app uses**:
   ```bash
   ollama pull llama3.2          # chat/generation model
   ollama pull nomic-embed-text  # embedding model
   ```
3. Make sure Ollama is running (it usually runs as a background service;
   otherwise start it with `ollama serve`).

## Setup

```bash
cd local-rag
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Then in the browser tab that opens:
1. Upload one or more PDF/DOCX/TXT/MD files in the sidebar.
2. Click **Process documents** (this loads, chunks, and embeds them).
3. Ask questions in the chat box. Each answer shows an expandable
   **Sources** section listing which chunks it drew from and their
   similarity scores.

## Configuration (sidebar)

- **Chat model / Embedding model** — swap for any models you've pulled
  in Ollama (e.g. `mistral`, `llama3.1`, `mxbai-embed-large`).
- **Chunk size / overlap** — larger chunks give the LLM more context per
  chunk but reduce retrieval precision; overlap prevents losing meaning
  at chunk boundaries.
- **Chunks to retrieve (top-k)** — more chunks = more context but more
  noise and a longer prompt.

## Possible extensions (good for a follow-up assignment)

- Swap the in-memory `VectorStore` for FAISS or Chroma for larger corpora.
- Add re-ranking (cross-encoder) on top of the initial similarity search.
- Stream the LLM's response token-by-token instead of waiting for the full reply.
- Add page-number metadata for PDFs so sources are cited more precisely.
- Support multi-turn context (include recent chat history in the prompt).
