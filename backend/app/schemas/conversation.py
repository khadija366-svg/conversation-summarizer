"""
Pydantic schemas for the conversation summarization feature.

- ConversationRequest: what /summarize accepts.
- ConversationSummary:  what /summarize returns.
- CustomQuestionRequest: what /ask accepts (transcript + a free-form question).
- CustomQuestionResponse: what /ask returns.
"""

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

MIN_TRANSCRIPT_LENGTH = 20
MAX_TRANSCRIPT_LENGTH = 10_000

MIN_QUESTION_LENGTH = 3
MAX_QUESTION_LENGTH = 300


def _validate_transcript(value: str) -> str:
    trimmed = value.strip()
    if not trimmed:
        raise ValueError("Please enter a conversation transcript.")
    if len(trimmed) < MIN_TRANSCRIPT_LENGTH:
        raise ValueError(
            f"Please enter a longer transcript (at least {MIN_TRANSCRIPT_LENGTH} characters)."
        )
    if len(trimmed) > MAX_TRANSCRIPT_LENGTH:
        raise ValueError(
            f"Transcript is too long (maximum {MAX_TRANSCRIPT_LENGTH:,} characters)."
        )
    return trimmed


class ConversationRequest(BaseModel):
    """Incoming request body for POST /api/conversations/summarize."""

    transcript: str = Field(..., description="Raw call or chat transcript text.")

    @field_validator("transcript")
    @classmethod
    def transcript_must_be_valid_length(cls, value: str) -> str:
        return _validate_transcript(value)


class ConversationSummary(BaseModel):
    """
    Structured summary of a customer conversation.

    This exact shape is also what we hand to the Groq API as a JSON schema
    for structured outputs, so the model is constrained to return data
    that already matches this model. We still validate on the way back in,
    because structured-output guarantees are provider-side and we don't
    want to trust a third party as our only safety layer.

    sentiment, resolution_status, and follow_up_required are nullable:
    not every conversation has a real sentiment to read, an issue to
    resolve, or a follow-up to track (e.g. a plain product question). The
    model is instructed to return null for these rather than forcing a
    value that doesn't genuinely apply - see summarization_prompt.txt
    rules 4-6.
    """

    summary: str = Field(..., description="1-3 sentence plain-language summary of the conversation.")
    key_points: list[str] = Field(
        ..., description="Short, factual bullet points (not full sentences copied from the transcript)."
    )
    customer_request: str = Field(
        ..., description="Specifically what the customer is asking for. Never vague (e.g. not 'billing issue')."
    )
    sentiment: Optional[Literal["positive", "neutral", "negative", "frustrated"]] = Field(
        default=None,
        description="Overall customer sentiment, or null if the conversation has no real sentiment to read.",
    )
    resolution_status: Optional[Literal["resolved", "unresolved", "unclear"]] = Field(
        default=None,
        description=(
            "'resolved'/'unresolved'/'unclear' if there was an issue or request to resolve, "
            "or null if the conversation never involved anything to resolve in the first place."
        ),
    )
    follow_up_required: Optional[bool] = Field(
        default=None,
        description="Whether future action is needed, or null if the concept doesn't apply to this conversation.",
    )
    topic_tags: list[str] = Field(
        ..., description="1-4 short topic tags, e.g. ['billing', 'refund'].", min_length=1, max_length=4
    )

    @field_validator("key_points")
    @classmethod
    def key_points_not_empty(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("key_points must contain at least one item")
        return value


class CustomQuestionRequest(BaseModel):
    """Incoming request body for POST /api/conversations/ask."""

    transcript: str = Field(..., description="Raw call or chat transcript text.")
    question: str = Field(..., description="A free-form question about the transcript.")

    @field_validator("transcript")
    @classmethod
    def transcript_must_be_valid_length(cls, value: str) -> str:
        return _validate_transcript(value)

    @field_validator("question")
    @classmethod
    def question_must_be_valid_length(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Please enter a question about the conversation.")
        if len(trimmed) < MIN_QUESTION_LENGTH:
            raise ValueError(f"Question is too short (minimum {MIN_QUESTION_LENGTH} characters).")
        if len(trimmed) > MAX_QUESTION_LENGTH:
            raise ValueError(f"Question is too long (maximum {MAX_QUESTION_LENGTH} characters).")
        return trimmed


class CustomQuestionResponse(BaseModel):
    """Response body for POST /api/conversations/ask."""

    answer: str = Field(..., description="A direct answer to the user's question, grounded in the transcript.")
    answerable: bool = Field(
        ...,
        description=(
            "False if the transcript does not contain enough information to answer the "
            "question - in that case, 'answer' should say so plainly rather than guessing."
        ),
    )