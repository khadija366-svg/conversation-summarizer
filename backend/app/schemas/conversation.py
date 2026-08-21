"""
Pydantic schemas for the conversation summarization feature.

- ConversationRequest: what the API accepts.
- ConversationSummary:  what the API (and the model) must return.
"""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

MIN_TRANSCRIPT_LENGTH = 20
MAX_TRANSCRIPT_LENGTH = 10_000


class ConversationRequest(BaseModel):
    """Incoming request body for POST /api/conversations/summarize."""

    transcript: str = Field(..., description="Raw call or chat transcript text.")

    @field_validator("transcript")
    @classmethod
    def transcript_must_be_valid_length(cls, value: str) -> str:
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


class ConversationSummary(BaseModel):
    """
    Structured summary of a customer conversation.

    This exact shape is also what we hand to the Groq API as a JSON schema
    for structured outputs, so the model is constrained to return data
    that already matches this model. We still validate on the way back in,
    because structured-output guarantees are provider-side and we don't
    want to trust a third party as our only safety layer.
    """

    summary: str = Field(..., description="1-3 sentence plain-language summary of the conversation.")
    key_points: list[str] = Field(
        ..., description="Short, factual bullet points (not full sentences copied from the transcript)."
    )
    customer_request: str = Field(
        ..., description="Specifically what the customer is asking for. Never vague (e.g. not 'billing issue')."
    )
    sentiment: Literal["positive", "neutral", "negative", "frustrated"] = Field(
        ..., description="Overall customer sentiment."
    )
    resolution_status: Literal["resolved", "unresolved", "unclear"] = Field(
        ...,
        description=(
            "'resolved' if the customer's issue/request was successfully handled, "
            "'unresolved' if it remains open or wasn't completed, "
            "'unclear' if the transcript doesn't give enough information to tell."
        ),
    )
    follow_up_required: bool = Field(
        ..., description="Whether any future action is still needed, independent of resolution_status."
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