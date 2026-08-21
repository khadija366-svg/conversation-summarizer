"""
Conversation summarization service.

Sends a transcript to Groq's API and returns a validated ConversationSummary.
Groq exposes an OpenAI-compatible Chat Completions endpoint
(https://api.groq.com/openai/v1), so we use the `openai` SDK pointed at
Groq's base URL rather than a separate SDK - this keeps the integration
small and lets us use the same `response_format=json_schema` structured-
output mechanism the OpenAI-compatible ecosystem shares.

Pydantic validation on the way back in is kept as a second safety layer
even though structured outputs are enabled - provider-side schema
enforcement is not a substitute for validating what we actually got back.

Each failure mode raises a distinct SummarizationError subclass carrying
its own `status_code`, so the router can return an accurate HTTP status
instead of collapsing every failure into a generic 502.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    PermissionDeniedError,
    RateLimitError,
)
from pydantic import ValidationError

from app.schemas.conversation import ConversationSummary

logger = logging.getLogger("conversation_summarizer")

_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "summarization_prompt.txt"
_SYSTEM_PROMPT = _PROMPT_PATH.read_text(encoding="utf-8")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_RETRIES = 2  # total attempts on *transient* failures; kept intentionally small


class SummarizationError(Exception):
    """
    Base class for all summarization failures. Each subclass carries the
    HTTP status code the router should return for it, and a `detail`
    message that's safe to show the user (never contains the API key or
    raw transcript).
    """

    status_code = 502

    def __init__(self, detail: str):
        self.detail = detail
        super().__init__(detail)


class SummarizationConfigError(SummarizationError):
    """Server misconfiguration (e.g. missing API key). Not the user's fault."""

    status_code = 500


class SummarizationAuthError(SummarizationError):
    """Groq rejected our credentials. Not the user's fault, not retryable."""

    status_code = 500


class SummarizationBadRequestError(SummarizationError):
    """
    The request itself was structurally invalid in a way that will never
    succeed on retry - e.g. empty transcript. Raised immediately without
    burning retry attempts.
    """

    status_code = 422


class SummarizationRateLimitError(SummarizationError):
    """Groq's rate limit was hit and retries were exhausted."""

    status_code = 429


class SummarizationTimeoutError(SummarizationError):
    """The request to Groq timed out on every attempt."""

    status_code = 504


class SummarizationConnectionError(SummarizationError):
    """Could not reach Groq at all (genuine network/connectivity issue)."""

    status_code = 503


class SummarizationFailedError(SummarizationError):
    """
    Retries were exhausted for a transient-but-not-network reason - e.g.
    the model kept returning malformed JSON, output that failed schema
    validation, or Groq returned a 400 that turned out to be intermittent
    rather than a genuinely invalid request (observed: identical input,
    identical length, succeeded on one attempt and failed with 400 on
    others - proof that a flat "never retry 400" policy was wrong for
    this API/model). This is the ambiguous "service had trouble" failure.
    """

    status_code = 502


def _get_client() -> OpenAI:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise SummarizationConfigError(
            "GROQ_API_KEY is not set. Add it to your .env file (see .env.example)."
        )
    return OpenAI(api_key=api_key, base_url=GROQ_BASE_URL)


def _response_json_schema() -> dict:
    """Build a JSON Schema for structured outputs from the Pydantic model."""
    schema = ConversationSummary.model_json_schema()
    # Groq's (OpenAI-compatible) structured outputs require
    # additionalProperties:false and every property listed under required.
    schema["additionalProperties"] = False
    schema["required"] = list(schema.get("properties", {}).keys())
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "conversation_summary",
            "schema": schema,
            "strict": True,
        },
    }


def _error_body(exc: APIStatusError) -> str:
    """
    Best-effort extraction of the actual error detail Groq sent back, so
    logs show *why* a request failed instead of just the status code.
    Different SDK versions/paths expose this differently, so we try a few.
    """
    for attr in ("body", "message"):
        value = getattr(exc, attr, None)
        if value:
            return str(value)
    try:
        return json.dumps(exc.response.json())
    except Exception:
        return str(exc)


def summarize_conversation(transcript: str, model: str | None = None) -> ConversationSummary:
    """
    Summarize a single conversation transcript using the Groq API.

    Retry policy:
    - RateLimitError, APITimeoutError, APIConnectionError, malformed JSON,
      schema-validation failures, and APIStatusError (including 400) are
      all treated as transient and retried up to MAX_RETRIES times.

      Note on 400s specifically: we previously treated 400 as a permanent,
      non-retryable failure (assuming it meant "transcript too long").
      Logs showed this was wrong - the exact same transcript, at the exact
      same length, succeeded on one request and failed with 400 on others
      run seconds apart. That behavior is inconsistent with a genuine
      "this request can never succeed" error, so 400 is now retried like
      other transient failures. The actual response body is logged on
      every 400 so a true content-length/schema problem can still be
      identified from the logs if one ever occurs.
    - AuthenticationError / PermissionDeniedError fail immediately - a bad
      API key won't become a good one on attempt two.

    Raises a SummarizationError subclass in all failure cases; each
    carries the HTTP status code the caller should return.
    """
    transcript = (transcript or "").strip()
    if not transcript:
        # Safety net - the router should already reject empty/short input
        # before this is ever called.
        raise SummarizationBadRequestError("Transcript must not be empty.")

    client = _get_client()
    model_name = model or os.environ.get("GROQ_MODEL", DEFAULT_MODEL)
    response_format = _response_json_schema()

    logger.info("summarization started (model=%s, transcript_len=%d)", model_name, len(transcript))

    last_error: str | None = None
    last_error_cls: type[SummarizationError] = SummarizationFailedError

    for attempt in range(1, MAX_RETRIES + 1):
        if attempt > 1:
            logger.info("summarization retry attempt %d/%d", attempt, MAX_RETRIES)

        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": transcript},
                ],
                response_format=response_format,
                temperature=0.2,
                max_tokens=2000,
            )
        except (AuthenticationError, PermissionDeniedError) as exc:
            logger.warning("summarization failed: authentication/permission error")
            raise SummarizationAuthError(
                "The summarization service is misconfigured (invalid API key). "
                "Please contact the site administrator."
            ) from exc
        except RateLimitError as exc:
            logger.warning("summarization attempt %d rate limited", attempt)
            last_error = "The summarization service is rate-limited right now."
            last_error_cls = SummarizationRateLimitError
            continue
        except APITimeoutError as exc:
            logger.warning("summarization attempt %d timed out", attempt)
            last_error = "The request to the summarization service timed out."
            last_error_cls = SummarizationTimeoutError
            continue
        except APIConnectionError as exc:
            logger.warning("summarization attempt %d: connection error", attempt)
            last_error = "Could not connect to the summarization service."
            last_error_cls = SummarizationConnectionError
            continue
        except APIStatusError as exc:
            body = _error_body(exc)
            if "max completion tokens" in body or "json_validate_failed" in body:
                # Groq ran out of output tokens mid-generation before it could
                # produce valid JSON. This is a max_tokens sizing issue, not a
                # transcript-length problem - flagged distinctly in the logs
                # so it's never mistaken for the "transcript too long" case
                # again (see summarizer.py history: that was a misdiagnosis).
                logger.warning(
                    "summarization attempt %d: Groq ran out of output tokens before "
                    "producing valid JSON (max_tokens may still be too low for this "
                    "response). Body: %s",
                    attempt, body,
                )
            else:
                logger.warning(
                    "summarization attempt %d: Groq returned status %s. Body: %s",
                    attempt, exc.status_code, body,
                )
            last_error = f"Groq API returned an error (status {exc.status_code})."
            last_error_cls = SummarizationFailedError
            continue

        raw_text = response.choices[0].message.content or ""

        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            logger.warning("summarization attempt %d: model returned invalid JSON", attempt)
            last_error = "The model returned an invalid response."
            last_error_cls = SummarizationFailedError
            continue

        try:
            summary = ConversationSummary.model_validate(data)
        except ValidationError as exc:
            logger.warning("summarization attempt %d: schema validation failed", attempt)
            last_error = "The model's response did not match the expected format."
            last_error_cls = SummarizationFailedError
            continue

        logger.info("summarization completed successfully (attempt %d)", attempt)
        return summary

    logger.error("summarization failed after %d attempt(s): %s", MAX_RETRIES, last_error)
    raise last_error_cls(
        last_error or "Failed to summarize the conversation after multiple attempts. Please try again."
    )