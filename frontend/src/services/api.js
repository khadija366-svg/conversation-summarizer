const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const SUMMARIZE_ENDPOINT = `${API_BASE_URL}/api/conversations/summarize`;
const ASK_ENDPOINT = `${API_BASE_URL}/api/conversations/ask`;
const REQUEST_TIMEOUT_MS = 30_000;

/**
 * A user-facing error. `message` is always safe to show directly in the UI.
 * `retryable` tells the caller whether a "Try again" action makes sense.
 */
export class SummarizeApiError extends Error {
  constructor(message, { retryable = true, status = null } = {}) {
    super(message);
    this.name = "SummarizeApiError";
    this.retryable = retryable;
    this.status = status;
  }
}

/**
 * Maps a backend status code to a user-facing message.
 *
 * Contract with the backend:
 *   422 - content problem (too short/too long/unprocessable input).
 *         `detail` is always a specific, ready-to-show message - use it.
 *   429 - Groq rate-limited us.
 *   503 - couldn't reach Groq at all (genuine connectivity issue).
 *   504 - request to Groq timed out.
 *   502 - Groq responded, but kept returning malformed/invalid output.
 *   500 - server misconfiguration (e.g. missing API key) - not the user's fault
 *         and not something retrying will fix, but we don't expose *why*.
 */
function friendlyMessageForStatus(status, detail) {
  switch (status) {
    case 422:
      return detail || "Please enter a valid conversation.";
    case 429:
      return "The AI service is temporarily busy. Please try again in a moment.";
    case 503:
      return "We couldn't reach the summarization service. Please try again in a moment.";
    case 504:
      return "The request took too long to respond. Please try again.";
    case 502:
      return "We're having trouble generating a summary right now. Please try again.";
    case 500:
      return "Something went wrong on our end. Please try again later.";
    default:
      return detail || "Something went wrong while analyzing the conversation. Please try again.";
  }
}

/**
 * Shared POST helper for both endpoints - handles the fetch, timeout,
 * network-failure, and status-code-to-message logic in one place so
 * summarizeConversation and askQuestion don't duplicate it.
 */
async function postJson(endpoint, body) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  let response;
  try {
    response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (err) {
    if (err.name === "AbortError") {
      // Client-side timeout - the browser gave up waiting before the
      // backend responded at all. Same user-facing message as a backend
      // 504, since from the user's perspective it's the same experience.
      throw new SummarizeApiError(
        "The request took too long to respond. Please try again.",
        { retryable: true }
      );
    }
    // fetch() throws a generic TypeError for network failures / CORS / DNS /
    // "server isn't running" - all of which look the same from the browser.
    throw new SummarizeApiError(
      "We couldn't reach the service. Please make sure the server is running and try again.",
      { retryable: true }
    );
  } finally {
    clearTimeout(timeoutId);
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    if (!response.ok) {
      throw new SummarizeApiError(friendlyMessageForStatus(response.status), {
        retryable: response.status !== 422,
        status: response.status,
      });
    }
    throw new SummarizeApiError(
      "Received an unexpected response from the server. Please try again.",
      { retryable: true, status: response.status }
    );
  }

  if (!response.ok) {
    throw new SummarizeApiError(friendlyMessageForStatus(response.status, payload?.detail), {
      // 422 = content problem - resubmitting the exact same input will
      // just fail again, so don't offer "Try again" for it.
      retryable: response.status !== 422,
      status: response.status,
    });
  }

  return payload;
}

/**
 * Sends a transcript to the backend and returns the parsed, validated
 * summary object. Throws SummarizeApiError with an already-user-friendly
 * message on any failure - components should render `error.message`
 * directly without further translation.
 */
export async function summarizeConversation(transcript) {
  const payload = await postJson(SUMMARIZE_ENDPOINT, { transcript });

  // Basic shape check so a malformed-but-200 response doesn't crash the UI.
  const requiredFields = [
    "summary",
    "key_points",
    "customer_request",
    "sentiment",
    "resolution_status",
    "follow_up_required",
    "topic_tags",
  ];
  const isWellFormed =
    payload &&
    requiredFields.every((field) => field in payload) &&
    Array.isArray(payload.key_points) &&
    Array.isArray(payload.topic_tags);

  if (!isWellFormed) {
    throw new SummarizeApiError(
      "Received an unexpected response from the server. Please try again.",
      { retryable: true }
    );
  }

  return payload;
}

/**
 * Sends a transcript and a free-form question to the backend and returns
 * { answer, answerable }. Separate endpoint from summarizeConversation -
 * the question isn't known in advance, so it can't be folded into the
 * fixed summary schema.
 */
export async function askQuestion(transcript, question) {
  const payload = await postJson(ASK_ENDPOINT, { transcript, question });

  const isWellFormed =
    payload && typeof payload.answer === "string" && typeof payload.answerable === "boolean";

  if (!isWellFormed) {
    throw new SummarizeApiError(
      "Received an unexpected response from the server. Please try again.",
      { retryable: true }
    );
  }

  return payload;
}

export { API_BASE_URL };
