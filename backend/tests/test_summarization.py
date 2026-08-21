"""
Unit tests for the conversation summarizer.

These tests do NOT make real calls to the Groq API - they mock the OpenAI
client so they run offline, deterministically, in CI. End-to-end tests
against the real Groq API live in `run_conversation_suite.py` at the repo
root (requires a real GROQ_API_KEY).
"""

import json
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
import pytest
from openai import AuthenticationError
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.schemas.conversation import (  # noqa: E402
    MAX_TRANSCRIPT_LENGTH,
    ConversationRequest,
    ConversationSummary,
)
from app.services import summarizer  # noqa: E402


VALID_SUMMARY = {
    "summary": "Customer was double-charged for order #4471. Agent confirmed and refunded it.",
    "key_points": ["Duplicate charge of $42.00", "Refund issued", "3-5 business days"],
    "customer_request": "Refund for a duplicate charge on order #4471",
    "sentiment": "neutral",
    "resolution_status": "resolved",
    "follow_up_required": False,
    "topic_tags": ["billing", "refund"],
}


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------

def test_conversation_summary_accepts_valid_data():
    summary = ConversationSummary.model_validate(VALID_SUMMARY)
    assert summary.sentiment == "neutral"
    assert summary.resolution_status == "resolved"


def test_conversation_summary_rejects_bad_sentiment():
    bad = {**VALID_SUMMARY, "sentiment": "angry"}  # not one of the allowed literals
    with pytest.raises(ValidationError):
        ConversationSummary.model_validate(bad)


def test_conversation_summary_rejects_bad_resolution_status():
    bad = {**VALID_SUMMARY, "resolution_status": "maybe"}
    with pytest.raises(ValidationError):
        ConversationSummary.model_validate(bad)


def test_conversation_summary_rejects_missing_field():
    bad = {k: v for k, v in VALID_SUMMARY.items() if k != "topic_tags"}
    with pytest.raises(ValidationError):
        ConversationSummary.model_validate(bad)


def test_conversation_summary_rejects_empty_key_points():
    bad = {**VALID_SUMMARY, "key_points": []}
    with pytest.raises(ValidationError):
        ConversationSummary.model_validate(bad)


def test_conversation_summary_rejects_too_many_topic_tags():
    bad = {**VALID_SUMMARY, "topic_tags": ["a", "b", "c", "d", "e"]}
    with pytest.raises(ValidationError):
        ConversationSummary.model_validate(bad)


def test_resolution_status_distinguishes_unresolved_from_unclear():
    unresolved = ConversationSummary.model_validate({**VALID_SUMMARY, "resolution_status": "unresolved"})
    unclear = ConversationSummary.model_validate({**VALID_SUMMARY, "resolution_status": "unclear"})
    assert unresolved.resolution_status == "unresolved"
    assert unclear.resolution_status == "unclear"
    assert unresolved.resolution_status != unclear.resolution_status


def test_resolved_with_follow_up_required_is_allowed():
    # A resolved issue can still need follow-up (e.g. scheduled technician visit).
    data = {**VALID_SUMMARY, "resolution_status": "resolved", "follow_up_required": True}
    summary = ConversationSummary.model_validate(data)
    assert summary.resolution_status == "resolved"
    assert summary.follow_up_required is True


# ---------------------------------------------------------------------------
# Request validation
# ---------------------------------------------------------------------------

def test_request_rejects_empty_transcript():
    with pytest.raises(ValidationError):
        ConversationRequest.model_validate({"transcript": ""})


def test_request_rejects_whitespace_only_transcript():
    with pytest.raises(ValidationError):
        ConversationRequest.model_validate({"transcript": "   \n\t  "})


def test_request_trims_whitespace():
    req = ConversationRequest.model_validate({"transcript": "  hello  "})
    assert req.transcript == "hello"


def test_request_rejects_transcript_over_max_length():
    too_long = "a" * (MAX_TRANSCRIPT_LENGTH + 1)
    with pytest.raises(ValidationError):
        ConversationRequest.model_validate({"transcript": too_long})


def test_request_accepts_transcript_at_max_length():
    exactly_max = "a" * MAX_TRANSCRIPT_LENGTH
    req = ConversationRequest.model_validate({"transcript": exactly_max})
    assert len(req.transcript) == MAX_TRANSCRIPT_LENGTH


# ---------------------------------------------------------------------------
# Service layer (mocked Groq client - no network)
# ---------------------------------------------------------------------------

def _mock_openai_response(content: str):
    mock_message = MagicMock()
    mock_message.content = content
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    return mock_response


def test_summarize_conversation_raises_without_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(summarizer.SummarizationError, match="GROQ_API_KEY"):
        summarizer.summarize_conversation("Customer: hi\nAgent: hello")


def test_summarize_conversation_raises_on_empty_transcript(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    with pytest.raises(summarizer.SummarizationError, match="empty"):
        summarizer.summarize_conversation("   ")


def test_summarize_conversation_returns_valid_summary(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _mock_openai_response(json.dumps(VALID_SUMMARY))

    with patch.object(summarizer, "_get_client", return_value=mock_client):
        result = summarizer.summarize_conversation("Customer: I was charged twice.")

    assert isinstance(result, ConversationSummary)
    assert result.resolution_status == "resolved"
    mock_client.chat.completions.create.assert_called_once()
    # Confirm structured-output schema was requested, not just a prompt instruction.
    _, kwargs = mock_client.chat.completions.create.call_args
    assert kwargs["response_format"]["type"] == "json_schema"


def test_summarize_conversation_retries_then_succeeds(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = [
        _mock_openai_response("not valid json"),
        _mock_openai_response(json.dumps(VALID_SUMMARY)),
    ]

    with patch.object(summarizer, "_get_client", return_value=mock_client):
        result = summarizer.summarize_conversation("Customer: hi")

    assert result.resolution_status == "resolved"
    assert mock_client.chat.completions.create.call_count == 2


def test_summarize_conversation_gives_up_after_max_retries(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _mock_openai_response("not valid json")

    with patch.object(summarizer, "_get_client", return_value=mock_client):
        with pytest.raises(summarizer.SummarizationError):
            summarizer.summarize_conversation("Customer: hi")

    assert mock_client.chat.completions.create.call_count == summarizer.MAX_RETRIES


def test_summarize_conversation_rejects_invalid_schema_after_retries(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    bad_data = {**VALID_SUMMARY, "sentiment": "angry"}
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _mock_openai_response(json.dumps(bad_data))

    with patch.object(summarizer, "_get_client", return_value=mock_client):
        with pytest.raises(summarizer.SummarizationError):
            summarizer.summarize_conversation("Customer: hi")


def test_summarize_conversation_fails_fast_on_invalid_api_key(monkeypatch):
    """An invalid/revoked API key should NOT be retried - it fails on the first attempt."""
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    response = httpx.Response(
        status_code=401,
        request=httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions"),
    )
    auth_error = AuthenticationError("invalid api key", response=response, body=None)

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = auth_error

    with patch.object(summarizer, "_get_client", return_value=mock_client):
        with pytest.raises(summarizer.SummarizationError, match="invalid API key|permission"):
            summarizer.summarize_conversation("Customer: hi")

    # Only one attempt should have been made - retrying a bad key is pointless.
    assert mock_client.chat.completions.create.call_count == 1


def test_summarize_conversation_error_never_leaks_api_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "super-secret-groq-key-12345")
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _mock_openai_response("not valid json")

    with patch.object(summarizer, "_get_client", return_value=mock_client):
        with pytest.raises(summarizer.SummarizationError) as exc_info:
            summarizer.summarize_conversation("Customer: hi")

    assert "super-secret-groq-key-12345" not in str(exc_info.value)
