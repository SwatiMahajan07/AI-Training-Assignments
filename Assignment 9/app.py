"""
app.py
------
Streamlit UI for the local RAG app.

Run with:
    streamlit run app.py

Requires Ollama running locally (https://ollama.com) with at least:
    ollama pull llama3.2
    ollama pull nomic-embed-text
"""

import os
import tempfile

import streamlit as st

from rag_engine import RAGPipeline

STORE_PATH = os.path.join(os.path.dirname(__file__), "data", "vector_store.pkl")

st.set_page_config(page_title="Local RAG with Ollama", page_icon="📚", layout="wide")

# --------------------------------------------------------------------------
# Session state setup
# --------------------------------------------------------------------------

if "pipeline" not in st.session_state:
    st.session_state.pipeline = None
if "messages" not in st.session_state:
    st.session_state.messages = []  # list of {"role", "content", "sources"}
if "indexed_files" not in st.session_state:
    st.session_state.indexed_files = []


def get_pipeline(chat_model, embed_model, chunk_size, chunk_overlap, top_k, host):
    """(Re)build the pipeline if settings changed, otherwise reuse it."""
    key = (chat_model, embed_model, chunk_size, chunk_overlap, top_k, host)
    if st.session_state.pipeline is None or st.session_state.get("pipeline_key") != key:
        pipeline = RAGPipeline(
            chat_model=chat_model,
            embed_model=embed_model,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            top_k=top_k,
            ollama_host=host or None,
        )
        # Reload any previously-saved index so users don't lose work on restart.
        if os.path.exists(STORE_PATH):
            from rag_engine import VectorStore

            pipeline.store = VectorStore.load(STORE_PATH)
        st.session_state.pipeline = pipeline
        st.session_state.pipeline_key = key
    return st.session_state.pipeline


# --------------------------------------------------------------------------
# Sidebar: configuration + document upload
# --------------------------------------------------------------------------

with st.sidebar:
    st.title("📚 Local RAG")
    st.caption("Ask questions about your own PDFs/docs, fully offline via Ollama.")

    st.subheader("Ollama settings")
    ollama_host = st.text_input(
        "Ollama host (leave blank for default)",
        value="",
        placeholder="http://localhost:11434",
    )
    chat_model = st.text_input("Chat model", value="llama3.2")
    embed_model = st.text_input("Embedding model", value="nomic-embed-text")

    st.subheader("Chunking")
    chunk_size = st.slider("Chunk size (words)", 100, 1000, 500, step=50)
    chunk_overlap = st.slider("Chunk overlap (words)", 0, 300, 80, step=10)

    st.subheader("Retrieval")
    top_k = st.slider("Chunks to retrieve per question", 1, 10, 4)

    pipeline = get_pipeline(chat_model, embed_model, chunk_size, chunk_overlap, top_k, ollama_host)

    st.divider()
    st.subheader("Upload documents")
    uploaded_files = st.file_uploader(
        "PDF, DOCX, TXT, or MD files",
        type=["pdf", "docx", "txt", "md"],
        accept_multiple_files=True,
    )

    if st.button("Process documents", type="primary", disabled=not uploaded_files):
        with st.spinner("Reading, chunking, and embedding..."):
            for uploaded in uploaded_files:
                if uploaded.name in st.session_state.indexed_files:
                    continue
                suffix = os.path.splitext(uploaded.name)[1]
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(uploaded.getbuffer())
                    tmp_path = tmp.name
                try:
                    n_chunks = pipeline.index_file(tmp_path)
                    st.session_state.indexed_files.append(uploaded.name)
                    st.toast(f"Indexed '{uploaded.name}' ({n_chunks} chunks)")
                except Exception as e:
                    st.error(f"Failed to process {uploaded.name}: {e}")
                finally:
                    os.unlink(tmp_path)
            os.makedirs(os.path.dirname(STORE_PATH), exist_ok=True)
            pipeline.store.save(STORE_PATH)

    if st.session_state.indexed_files:
        st.subheader("Indexed files")
        for name in st.session_state.indexed_files:
            st.write(f"✅ {name}")

    if st.button("Clear index"):
        pipeline.store.chunks = []
        pipeline.store.vectors = None
        st.session_state.indexed_files = []
        if os.path.exists(STORE_PATH):
            os.remove(STORE_PATH)
        st.success("Index cleared.")
        st.rerun()

# --------------------------------------------------------------------------
# Main panel: chat interface
# --------------------------------------------------------------------------

st.header("Ask your documents")

if pipeline.store.is_empty():
    st.info("Upload documents in the sidebar and click 'Process documents' to get started.")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("Sources"):
                for s in msg["sources"]:
                    st.write(f"- {s['source']} (chunk {s['chunk_index']}, similarity {s['score']})")

question = st.chat_input("Ask a question about your uploaded documents...")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                result = pipeline.ask(question)
                st.markdown(result["answer"])
                if result["sources"]:
                    with st.expander("Sources"):
                        for s in result["sources"]:
                            st.write(f"- {s['source']} (chunk {s['chunk_index']}, similarity {s['score']})")
                st.session_state.messages.append(
                    {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
                )
            except Exception as e:
                error_msg = (
                    f"Error contacting Ollama: {e}\n\n"
                    "Make sure Ollama is running (`ollama serve`) and that you've pulled "
                    "the models set in the sidebar, e.g.:\n"
                    "`ollama pull llama3.2` and `ollama pull nomic-embed-text`"
                )
                st.error(error_msg)
