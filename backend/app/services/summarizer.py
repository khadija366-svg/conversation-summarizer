"""
Conversation summarization + custom-question service.

Sends a transcript to Groq's API and returns either a validated
ConversationSummary (summarize_conversation) or a validated
CustomQuestionResponse answering a free-form question about the transcript
(ask_custom_question). Groq exposes an OpenAI-compatible Chat Completions
endpoint (https://api.groq.com/openai/v1), so we use the `openai` SDK
pointed at Groq's base URL rather than a separate SDK - this keeps the
integration small and lets us use the same `response_format=json_schema`
structured-output mechanism the OpenAI-compatible ecosystem shares.

Pydantic validation on the way back in is kept as a second safety layer
even though structured outputs are enabled - provider-side schema
enforcement is not a substitute for validating what we actually got back.

Each failure mode raises a distinct SummarizationError subclass carrying
its own `status_code`, so the router can return an accurate HTTP status
instead of collapsing every failure into a generic 502. Both entry points
share the same retry/error-classification logic via _call_groq_structured.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import TypeVar

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    PermissionDeniedError,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

from app.schemas.conversation import ConversationSummary, CustomQuestionResponse

logger = logging.getLogger("conversation_summarizer")

_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
_SUMMARIZATION_SYSTEM_PROMPT = (_PROMPTS_DIR / "summarization_prompt.txt").read_text(encoding="utf-8")
_QUESTION_ANSWERING_SYSTEM_PROMPT = (_PROMPTS_DIR / "question_answering_prompt.txt").read_text(encoding="utf-8")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_RETRIES = 2  # total attempts on *transient* failures; kept intentionally small

T = TypeVar("T", bound=BaseModel)


class SummarizationError(Exception):
    """
    Base class for all Groq-call failures (summarization and custom
    question answering both raise these). Each subclass carries the HTTP
    status code the router should return for it, and a `detail` message
    that's safe to show the user (never contains the API key or raw
    transcript).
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


def _response_json_schema(model_cls: type[BaseModel], schema_name: str) -> dict:
    """Build a JSON Schema for structured outputs from a Pydantic model."""
    schema = model_cls.model_json_schema()
    # Groq's (OpenAI-compatible) structured outputs require
    # additionalProperties:false and every property listed under required.
    # Note: fields that are Optional[...] in the Pydantic model still get
    # listed as "required" here - in JSON Schema, "required" means the key
    # must be present, not that its value can't be null. Nullable fields
    # (sentiment, resolution_status, follow_up_required) satisfy this via
    # their anyOf-with-null typing, so this is compatible with strict mode.
    schema["additionalProperties"] = False
    schema["required"] = list(schema.get("properties", {}).keys())
    return {
        "type": "json_schema",
        "json_schema": {
            "name": schema_name,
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


def _call_groq_structured(
    *,
    system_prompt: str,
    user_content: str,
    response_model: type[T],
    schema_name: str,
    log_label: str,
    max_tokens: int,
    model: str | None = None,
) -> T:
    """
    Shared call+retry+validate logic for any Groq structured-output call.
    Used by both summarize_conversation and ask_custom_question so the
    error classification (rate limits, timeouts, 400s, malformed JSON,
    schema failures) only needs to be maintained in one place.

    Retry policy:
    - RateLimitError, APITimeoutError, APIConnectionError, malformed JSON,
      schema-validation failures, and APIStatusError (including 400) are
      all treated as transient and retried up to MAX_RETRIES times.

      Note on 400s specifically: 400 was previously treated as a
      permanent, non-retryable failure (assuming it meant "input too
      long"). Logs showed this was wrong - the exact same input, at the
      exact same length, succeeded on one request and failed with 400 on
      others run seconds apart. That behavior is inconsistent with a
      genuine "this request can never succeed" error, so 400 is retried
      like other transient failures. The actual response body is logged
      on every 400 so a true content/schema problem can still be
      identified from the logs if one ever occurs.
    - AuthenticationError / PermissionDeniedError fail immediately - a bad
      API key won't become a good one on attempt two.

    Raises a SummarizationError subclass in all failure cases; each
    carries the HTTP status code the caller should return.
    """
    client = _get_client()
    model_name = model or os.environ.get("GROQ_MODEL", DEFAULT_MODEL)
    response_format = _response_json_schema(response_model, schema_name)

    logger.info("%s started (model=%s, input_len=%d)", log_label, model_name, len(user_content))

    last_error: str | None = None
    last_error_cls: type[SummarizationError] = SummarizationFailedError

    for attempt in range(1, MAX_RETRIES + 1):
        if attempt > 1:
            logger.info("%s retry attempt %d/%d", log_label, attempt, MAX_RETRIES)

        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                response_format=response_format,
                temperature=0.2,
                max_tokens=max_tokens,
            )
        except (AuthenticationError, PermissionDeniedError) as exc:
            logger.warning("%s failed: authentication/permission error", log_label)
            raise SummarizationAuthError(
                "The service is misconfigured (invalid API key). Please contact the site administrator."
            ) from exc
        except RateLimitError:
            logger.warning("%s attempt %d rate limited", log_label, attempt)
            last_error = "The service is rate-limited right now."
            last_error_cls = SummarizationRateLimitError
            continue
        except APITimeoutError:
            logger.warning("%s attempt %d timed out", log_label, attempt)
            last_error = "The request timed out."
            last_error_cls = SummarizationTimeoutError
            continue
        except APIConnectionError:
            logger.warning("%s attempt %d: connection error", log_label, attempt)
            last_error = "Could not connect to the service."
            last_error_cls = SummarizationConnectionError
            continue
        except APIStatusError as exc:
            body = _error_body(exc)
            if "max completion tokens" in body or "json_validate_failed" in body:
                # Ran out of output tokens mid-generation before producing
                # valid JSON. This is a max_tokens sizing issue, not an
                # input-length problem - flagged distinctly so it's never
                # mistaken for "input too long" again.
                logger.warning(
                    "%s attempt %d: Groq ran out of output tokens before producing valid "
                    "JSON (max_tokens may still be too low for this response). Body: %s",
                    log_label, attempt, body,
                )
            else:
                logger.warning(
                    "%s attempt %d: Groq returned status %s. Body: %s",
                    log_label, attempt, exc.status_code, body,
                )
            last_error = f"Groq API returned an error (status {exc.status_code})."
            last_error_cls = SummarizationFailedError
            continue

        raw_text = response.choices[0].message.content or ""

        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError:
            logger.warning("%s attempt %d: model returned invalid JSON", log_label, attempt)
            last_error = "The model returned an invalid response."
            last_error_cls = SummarizationFailedError
            continue

        try:
            result = response_model.model_validate(data)
        except ValidationError:
            logger.warning("%s attempt %d: schema validation failed", log_label, attempt)
            last_error = "The model's response did not match the expected format."
            last_error_cls = SummarizationFailedError
            continue

        logger.info("%s completed successfully (attempt %d)", log_label, attempt)
        return result

    logger.error("%s failed after %d attempt(s): %s", log_label, MAX_RETRIES, last_error)
    raise last_error_cls(
        last_error or "Failed after multiple attempts. Please try again."
    )


def summarize_conversation(transcript: str, model: str | None = None) -> ConversationSummary:
    """Summarize a single conversation transcript using the Groq API."""
    transcript = (transcript or "").strip()
    if not transcript:
        # Safety net - the router should already reject empty/short input
        # before this is ever called.
        raise SummarizationBadRequestError("Transcript must not be empty.")

    return _call_groq_structured(
        system_prompt=_SUMMARIZATION_SYSTEM_PROMPT,
        user_content=transcript,
        response_model=ConversationSummary,
        schema_name="conversation_summary",
        log_label="summarization",
        max_tokens=2000,
        model=model,
    )


def ask_custom_question(transcript: str, question: str, model: str | None = None) -> CustomQuestionResponse:
    """
    Answer a free-form question about a transcript using the Groq API.
    Separate call from summarize_conversation - the question is not known
    in advance, so it can't be folded into the fixed summarization schema.
    Uses its own prompt (question_answering_prompt.txt) that instructs the
    model to answer only from what's in the transcript, and to say so
    plainly if the transcript doesn't contain the answer, rather than
    inferring or guessing.
    """
    transcript = (transcript or "").strip()
    question = (question or "").strip()
    if not transcript:
        raise SummarizationBadRequestError("Transcript must not be empty.")
    if not question:
        raise SummarizationBadRequestError("Question must not be empty.")

    user_content = f"Transcript:\n{transcript}\n\nQuestion: {question}"

    return _call_groq_structured(
        system_prompt=_QUESTION_ANSWERING_SYSTEM_PROMPT,
        user_content=user_content,
        response_model=CustomQuestionResponse,
        schema_name="custom_question_response",
        log_label="question answering",
        max_tokens=500,
        model=model,
    )