"""
Builds or loads the vector store (FAISS or Qdrant), abstracting away
the differences between the two backends.
"""
import os
import config


def build_vector_store(chunks, embeddings):
    """Create a new vector store from document chunks and persist it."""
    if config.VECTOR_STORE == "faiss":
        from langchain_community.vectorstores import FAISS
        store = FAISS.from_documents(chunks, embeddings)
        os.makedirs(config.FAISS_INDEX_DIR, exist_ok=True)
        store.save_local(config.FAISS_INDEX_DIR)
        print(f"[INFO] FAISS index saved to {config.FAISS_INDEX_DIR}")
        return store

    elif config.VECTOR_STORE == "qdrant":
        from langchain_qdrant import QdrantVectorStore
        from qdrant_client import QdrantClient

        if config.QDRANT_URL:
            client = QdrantClient(url=config.QDRANT_URL, api_key=config.QDRANT_API_KEY)
        else:
            os.makedirs(config.QDRANT_LOCAL_PATH, exist_ok=True)
            client = QdrantClient(path=config.QDRANT_LOCAL_PATH)

        store = QdrantVectorStore.from_documents(
            chunks,
            embeddings,
            collection_name=config.QDRANT_COLLECTION,
            url=config.QDRANT_URL,
            path=None if config.QDRANT_URL else config.QDRANT_LOCAL_PATH,
        )
        print(f"[INFO] Qdrant collection '{config.QDRANT_COLLECTION}' populated.")
        return store

    else:
        raise ValueError(f"Unknown VECTOR_STORE: {config.VECTOR_STORE}")


def load_vector_store(embeddings):
    """Load a previously persisted vector store."""
    if config.VECTOR_STORE == "faiss":
        from langchain_community.vectorstores import FAISS
        if not os.path.isdir(config.FAISS_INDEX_DIR):
            raise FileNotFoundError(
                f"No FAISS index found at {config.FAISS_INDEX_DIR}. Run ingest.py first."
            )
        return FAISS.load_local(
            config.FAISS_INDEX_DIR, embeddings, allow_dangerous_deserialization=True
        )

    elif config.VECTOR_STORE == "qdrant":
        from langchain_qdrant import QdrantVectorStore
        from qdrant_client import QdrantClient

        if config.QDRANT_URL:
            client = QdrantClient(url=config.QDRANT_URL, api_key=config.QDRANT_API_KEY)
        else:
            client = QdrantClient(path=config.QDRANT_LOCAL_PATH)

        return QdrantVectorStore(
            client=client,
            collection_name=config.QDRANT_COLLECTION,
            embedding=embeddings,
        )

    else:
        raise ValueError(f"Unknown VECTOR_STORE: {config.VECTOR_STORE}")
