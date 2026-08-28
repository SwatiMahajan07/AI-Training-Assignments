import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# --- Ollama ---
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "llama3.1")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")

# --- Storage ---
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "chatbot.db")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")

# --- Chunking ---
CHUNK_SIZE = 900          # characters
CHUNK_OVERLAP = 150       # characters
CSV_ROWS_PER_CHUNK = 1    # 1 = one chunk per row (best for row-level lookup)

# --- Retrieval ---
TOP_K = 5

# --- Conversation ---
HISTORY_TURNS = 6         # number of prior user+assistant turn PAIRS to include in the prompt

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
