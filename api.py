from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app import ask

api = FastAPI(title="Ask the pdf")

class Question(BaseModel):
    question: str

@api.get("/health")
def health():
    return {"status": "Ok"}

@api.post("/ask")
def ask_endpoint(q: Question):
    question = q.question.strip()
    if not question:
        raise HTTPException(status_code= 400, detail = "Question can not be empty")

    try:
        answer, sources = ask(question)
    except RuntimeError as e:
        raise HTTPException(status_code= 503, detail=str(e))

    return {
        "answer": answer,
        "sources": [chunk[:200] for chunk in sources],
    }


