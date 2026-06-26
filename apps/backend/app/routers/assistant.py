from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.core.db import get_db
from backend.app.schemas.schemas import ChatRequest, ChatResponse
from backend.app.services.ai_assistant import ai_assistant

router = APIRouter(prefix="/assistant", tags=["AI Assistant"])

@router.post("/chat", response_model=ChatResponse)
def chat_with_assistant(request: ChatRequest, db: Session = Depends(get_db)):
    """
    Interact with the Aviation intelligence AI assistant.
    Parses natural language requests and converts them into direct SQL queries to retrieve live aviation data.
    """
    result = ai_assistant.parse_and_execute(request.message, db)
    return ChatResponse(
        answer=result["answer"],
        data=result["data"],
        visualization_type=result["visualization_type"]
    )
