"""
FastAPI endpoints for RAG chatbot
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.rag.rag_chatbot import RAGChatbot
import os


app = FastAPI()

# Initialize chatbot at module level (synchronous)
chatbot = RAGChatbot()
if not chatbot.initialize():
    print("Warning: Failed to initialize chatbot")


class QuestionRequest(BaseModel):
    question: str


class IngestRequest(BaseModel):
    data_path: str = None


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "healthy", "chatbot_initialized": chatbot is not None}


@app.post("/ask")
def ask_question(request: QuestionRequest):
    """Ask a question to the chatbot"""
    if not request.question:
        raise HTTPException(status_code=400, detail="Question is required")
    
    try:
        result = chatbot.answer(request.question)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest")
def ingest_data(request: IngestRequest):
    """Re-ingest data (reload chunks and rebuild vector store)"""
    global chatbot
    
    # If data_path provided, use it; otherwise use default
    csv_path = request.data_path or "data/processed/processed_chunks.csv"
    
    if not os.path.exists(csv_path):
        raise HTTPException(status_code=404, detail=f"Data file not found: {csv_path}")
    
    try:
        if chatbot.load_processed_chunks(csv_path):
            if chatbot.build_vector_store():
                return {"status": "success", "chunks_loaded": len(chatbot.chunks)}
            else:
                raise HTTPException(status_code=500, detail="Failed to build vector store")
        else:
            raise HTTPException(status_code=500, detail="Failed to load chunks")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
