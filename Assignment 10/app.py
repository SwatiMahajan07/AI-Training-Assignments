"""
Streamlit UI for the RAG chatbot.

Usage:
    streamlit run app.py
"""
import os
import streamlit as st

import config
from utils.document_loader import load_documents, split_documents
from utils.vector_store import build_vector_store, load_vector_store
from chatbot import build_chain, format_sources

st.set_page_config(page_title="RAG Chatbot", page_icon="📚", layout="wide")
st.title("📚 RAG Chatbot — LangChain + FAISS/Qdrant + OpenAI/Ollama")

with st.sidebar:
    st.header("Setup")
    st.markdown(
        f"**LLM provider:** `{config.LLM_PROVIDER}`  \n"
        f"**Embedding provider:** `{config.EMBEDDING_PROVIDER}`  \n"
        f"**Vector store:** `{config.VECTOR_STORE}`"
    )
    st.caption("Change these in your .env file.")

    uploaded_files = st.file_uploader(
        "Upload PDF / TXT / MD files", accept_multiple_files=True,
        type=["pdf", "txt", "md"]
    )
    if st.button("Ingest documents", use_container_width=True):
        if not uploaded_files:
            st.warning("Please upload at least one file first.")
        else:
            os.makedirs(config.DATA_DIR, exist_ok=True)
            for f in uploaded_files:
                with open(os.path.join(config.DATA_DIR, f.name), "wb") as out:
                    out.write(f.getbuffer())
            with st.spinner("Loading, splitting and embedding documents..."):
                docs = load_documents(config.DATA_DIR)
                chunks = split_documents(docs, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
                embeddings = config.get_embeddings()
                build_vector_store(chunks, embeddings)
            st.success(f"Ingested {len(chunks)} chunks into {config.VECTOR_STORE}.")
            st.session_state.pop("chain", None)  # force rebuild

if "chain" not in st.session_state:
    try:
        st.session_state.chain = build_chain()
    except FileNotFoundError:
        st.session_state.chain = None

if "history" not in st.session_state:
    st.session_state.history = []

if st.session_state.chain is None:
    st.info("Upload documents and click **Ingest documents** in the sidebar to get started.")
else:
    for role, text in st.session_state.history:
        with st.chat_message(role):
            st.markdown(text)

    query = st.chat_input("Ask a question about your documents...")
    if query:
        st.session_state.history.append(("user", query))
        with st.chat_message("user"):
            st.markdown(query)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                result = st.session_state.chain.invoke({"question": query})
                answer = result["answer"]
                sources = result.get("source_documents", [])
                st.markdown(answer)
                if sources:
                    with st.expander("Sources"):
                        st.text(format_sources(sources))
        st.session_state.history.append(("assistant", answer))
