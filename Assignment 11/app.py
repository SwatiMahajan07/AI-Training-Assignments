import os
import shutil

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

import db
from config import UPLOAD_DIR
from rag.pipeline import ingest_file, answer_question

app = FastAPI(title="Multi-Source RAG Chatbot")

db.init_db()


# ---------- schemas ----------

class ChatRequest(BaseModel):
    conversation_id: int
    message: str


class NewConversationRequest(BaseModel):
    title: str | None = None


# ---------- documents ----------

@app.post("/api/upload")
async def upload(files: list[UploadFile] = File(...)):
    results = []
    errors = []
    for f in files:
        dest = os.path.join(UPLOAD_DIR, f.filename)
        with open(dest, "wb") as out:
            shutil.copyfileobj(f.file, out)
        try:
            result = ingest_file(dest, f.filename)
            results.append(result)
        except Exception as e:
            errors.append({"filename": f.filename, "error": str(e)})
    return {"ingested": results, "errors": errors}


@app.get("/api/documents")
def documents():
    return db.list_documents()


# ---------- conversations ----------

@app.post("/api/conversations")
def new_conversation(req: NewConversationRequest):
    conv_id = db.create_conversation(req.title)
    return {"conversation_id": conv_id}


@app.get("/api/conversations")
def conversations():
    return db.list_conversations()


@app.get("/api/conversations/{conversation_id}/messages")
def conversation_messages(conversation_id: int):
    return db.get_messages(conversation_id)


# ---------- chat ----------

@app.post("/api/chat")
def chat_endpoint(req: ChatRequest):
    try:
        result = answer_question(req.conversation_id, req.message)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------- static frontend ----------

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join("static", "index.html"))
