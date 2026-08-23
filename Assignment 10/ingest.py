"""
Ingestion pipeline: load PDFs/text -> split into chunks -> embed -> store in
FAISS or Qdrant (selected via config.VECTOR_STORE).

Usage:
    python ingest.py --source_dir ./data
"""
import argparse
import config
from utils.document_loader import load_documents, split_documents
from utils.vector_store import build_vector_store


def main():
    parser = argparse.ArgumentParser(description="Ingest documents into the vector store.")
    parser.add_argument("--source_dir", default=config.DATA_DIR,
                         help="Folder containing PDF/TXT/MD files (default: ./data)")
    args = parser.parse_args()

    print(f"[INFO] LLM_PROVIDER={config.LLM_PROVIDER} | "
          f"EMBEDDING_PROVIDER={config.EMBEDDING_PROVIDER} | "
          f"VECTOR_STORE={config.VECTOR_STORE}")

    documents = load_documents(args.source_dir)
    chunks = split_documents(documents, config.CHUNK_SIZE, config.CHUNK_OVERLAP)

    embeddings = config.get_embeddings()
    build_vector_store(chunks, embeddings)

    print("[DONE] Ingestion complete. You can now run chatbot.py")


if __name__ == "__main__":
    main()
