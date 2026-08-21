import logging

from fastapi import APIRouter, HTTPException

from app.schemas.conversation import ConversationRequest, ConversationSummary
from app.services.summarizer import SummarizationError, summarize_conversation

logger = logging.getLogger("conversation_summarizer")

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.post("/summarize", response_model=ConversationSummary)
def summarize(request: ConversationRequest) -> ConversationSummary:
    """
    Accepts a raw conversation transcript and returns a structured summary:
    summary, key points, customer request, sentiment, resolution status,
    follow-up flag, and topic tags.

    Note: length/blank validation already happened in ConversationRequest
    before this function runs - Pydantic rejects invalid transcripts with
    a 422 (see main.py's RequestValidationError handler) before Groq is
    ever called.
    """
    logger.info("summarize request received (transcript_len=%d)", len(request.transcript))
    try:
        return summarize_conversation(request.transcript)
    except SummarizationError as exc:
        # exc.status_code is set per-subclass in summarizer.py (422/429/500/503/504/502),
        # so this returns an accurate status instead of a blanket 502.
        logger.warning("summarize request failed (%d): %s", exc.status_code, exc.detail)
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc