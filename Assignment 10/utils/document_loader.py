"""
Loads PDF and text documents from a directory and splits them into chunks
ready for embedding.
"""
import os
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter


def load_documents(source_dir: str):
    """Walk source_dir and load every .pdf and .txt/.md file into LangChain Documents."""
    documents = []
    if not os.path.isdir(source_dir):
        raise FileNotFoundError(f"Source directory not found: {source_dir}")

    for root, _, files in os.walk(source_dir):
        for fname in files:
            fpath = os.path.join(root, fname)
            ext = fname.lower().rsplit(".", 1)[-1] if "." in fname else ""

            try:
                if ext == "pdf":
                    loader = PyPDFLoader(fpath)
                    documents.extend(loader.load())
                elif ext in ("txt", "md"):
                    loader = TextLoader(fpath, encoding="utf-8")
                    documents.extend(loader.load())
                else:
                    continue  # skip unsupported file types
            except Exception as e:
                print(f"[WARN] Failed to load {fpath}: {e}")

    if not documents:
        raise ValueError(
            f"No PDF/TXT/MD documents found in '{source_dir}'. "
            "Add files there before running ingestion."
        )

    print(f"[INFO] Loaded {len(documents)} raw document(s)/page(s) from {source_dir}")
    return documents


def split_documents(documents, chunk_size: int = 1000, chunk_overlap: int = 150):
    """Split loaded documents into overlapping chunks for better retrieval quality."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    print(f"[INFO] Split into {len(chunks)} chunk(s) "
          f"(chunk_size={chunk_size}, overlap={chunk_overlap})")
    return chunks
