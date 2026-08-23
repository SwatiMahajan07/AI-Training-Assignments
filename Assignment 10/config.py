"""
Central configuration for the RAG chatbot.
All provider/backend switches are controlled via environment variables (.env).
"""
import os
from dotenv import load_dotenv

load_dotenv()


def _get_bool(name, default=False):
    return os.getenv(name, str(default)).lower() in ("1", "true", "yes")


# Provider switches
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai").lower()          # openai | ollama | groq
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "openai").lower()  # openai | ollama | huggingface
VECTOR_STORE = os.getenv("VECTOR_STORE", "faiss").lower()           # faiss | qdrant

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

# Ollama
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "llama3.1")
OLLAMA_EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")

# Groq (LLM only — Groq has no embeddings endpoint)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_CHAT_MODEL = os.getenv("GROQ_CHAT_MODEL", "llama-3.1-8b-instant")

# HuggingFace (local, free embeddings — good default pairing for Groq)
HF_EMBEDDING_MODEL = os.getenv("HF_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# Qdrant
QDRANT_URL = os.getenv("QDRANT_URL") or None
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY") or None
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "docs_collection")
QDRANT_LOCAL_PATH = "./qdrant_data"  # used when QDRANT_URL is not set

# FAISS
FAISS_INDEX_DIR = os.getenv("FAISS_INDEX_DIR", "./faiss_index")

# Chunking
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 1000))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 150))

# Retrieval
RETRIEVAL_K = int(os.getenv("RETRIEVAL_K", 4))

# Data
DATA_DIR = os.getenv("DATA_DIR", "./data")


def get_embeddings():
    """Return a LangChain embeddings object based on EMBEDDING_PROVIDER."""
    if EMBEDDING_PROVIDER == "openai":
        from langchain_openai import OpenAIEmbeddings
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set but EMBEDDING_PROVIDER=openai")
        return OpenAIEmbeddings(model=OPENAI_EMBEDDING_MODEL, api_key=OPENAI_API_KEY)
    elif EMBEDDING_PROVIDER == "ollama":
        from langchain_ollama import OllamaEmbeddings
        return OllamaEmbeddings(model=OLLAMA_EMBEDDING_MODEL, base_url=OLLAMA_BASE_URL)
    elif EMBEDDING_PROVIDER == "huggingface":
        from langchain_huggingface import HuggingFaceEmbeddings
        return HuggingFaceEmbeddings(model_name=HF_EMBEDDING_MODEL)
    else:
        raise ValueError(f"Unknown EMBEDDING_PROVIDER: {EMBEDDING_PROVIDER}")


def get_llm():
    """Return a LangChain chat model object based on LLM_PROVIDER."""
    if LLM_PROVIDER == "openai":
        from langchain_openai import ChatOpenAI
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set but LLM_PROVIDER=openai")
        return ChatOpenAI(model=OPENAI_CHAT_MODEL, api_key=OPENAI_API_KEY, temperature=0.2)
    elif LLM_PROVIDER == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=OLLAMA_CHAT_MODEL, base_url=OLLAMA_BASE_URL, temperature=0.2)
    elif LLM_PROVIDER == "groq":
        from langchain_groq import ChatGroq
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is not set but LLM_PROVIDER=groq")
        return ChatGroq(model=GROQ_CHAT_MODEL, api_key=GROQ_API_KEY, temperature=0.2)
    else:
        raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")
