from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.services.faq_assistant import answer_faq_question, list_faq_topics

router = APIRouter(prefix="/faq", tags=["Local AI FAQ Assistant"])


class FaqAskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    mode: str = Field(default="beginner", pattern="^(beginner|pro)$")
    use_local_llm: bool = True


@router.get("/topics")
def get_faq_topics(mode: str = Query(default="beginner", pattern="^(beginner|pro)$")):
    return {
        "mode": mode,
        "engine": "local_faq_nlp",
        "topics": list_faq_topics(mode=mode),
    }


@router.post("/ask")
async def ask_faq_assistant(payload: FaqAskRequest):
    return await answer_faq_question(
        question=payload.question,
        mode=payload.mode,
        use_local_llm=payload.use_local_llm,
    )
