# Conversation Summarizer

Turns a raw customer support conversation (call or chat transcript) into a
concise, structured summary: what happened, the key points, exactly what the
customer wanted, their sentiment, whether it was resolved, whether follow-up
is needed, and topic tags for routing. A FastAPI backend calls Groq; a React
frontend presents the result as a polished interface, not raw JSON.

## Features

- AI conversation summarization
- Structured output (strict JSON schema, validated twice: by Groq and by Pydantic)
- Sentiment analysis (`positive` / `neutral` / `negative` / `frustrated`)
- Resolution detection (`resolved` / `unresolved` / `unclear`)
- Follow-up detection, independent of resolution status
- Topic extraction
- FastAPI backend with a documented REST endpoint
- React + Vite frontend, component-based, no raw JSON shown to the user
- Groq integration (`openai/gpt-oss-120b` by default)
- Pydantic request/response validation, including a 10,000-character transcript limit
- Error handling for every failure mode in the request lifecycle
- Retry handling for transient failures, fail-fast for bad credentials
- Automated backend testing (21 unit tests, no real API key required)

## Architecture

```
React (Vite)
      |
      v
FastAPI   (POST /api/conversations/summarize)
      |
      v
Pydantic  (request validation)
      |
      v
Groq API  (openai/gpt-oss-120b, structured outputs)
      |
      v
Pydantic  (response validation - second safety layer)
      |
      v
React UI
```

The Groq API key lives only in `backend/.env` and is used only by the FastAPI
process. The browser never sees it - the frontend only ever talks to the
FastAPI backend.

## Tech Stack

**Frontend:** React, Vite, plain CSS (no UI framework)
**Backend:** Python, FastAPI, Pydantic
**AI:** Groq, `openai/gpt-oss-120b` (via the OpenAI-compatible `openai` SDK, pointed at `https://api.groq.com/openai/v1`)
**Testing:** pytest

## Setup

### Backend

```bash
cd backend
python -m venv .venv

# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env`:

```
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

Get a key at https://console.groq.com.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
```

`frontend/.env` defaults to:

```
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Running

Backend:

```bash
cd backend
uvicorn app.main:app --reload
```

Frontend (separate terminal):

```bash
cd frontend
npm run dev
```

Open the URL Vite prints (typically `http://localhost:5173`).

## API

Interactive Swagger docs are available once the backend is running, at
`http://localhost:8000/docs`.

### `GET /health`

Liveness check for the backend process. Returns `200` without calling Groq
(a health check that depends on a third-party API isn't actually cheap or
fast, so Groq-specific failures surface on the summarize endpoint instead).

```json
{ "status": "ok", "service": "conversation-summarizer-api" }
```

### `POST /api/conversations/summarize`

**Request:**

```json
{
  "transcript": "Customer: My order hasn't arrived yet..."
}
```

**Response (200):**

```json
{
  "summary": "Customer's order has not arrived past the expected delivery date. The agent escalated the shipment with the carrier.",
  "key_points": ["Order delayed past Monday delivery date", "Package stuck at regional facility", "Escalated with carrier"],
  "customer_request": "Delivery of order #8821, or a refund if it doesn't arrive by Saturday",
  "sentiment": "negative",
  "resolution_status": "unresolved",
  "follow_up_required": true,
  "topic_tags": ["shipping", "delivery"]
}
```

**Error responses:**

| Status | Meaning |
|---|---|
| 422 | Invalid request body (empty/whitespace-only transcript, transcript over 10,000 characters), or the model's output failed schema validation |
| 502 | Could not get a valid summary from Groq (invalid API key, rate limit, timeout, connection failure, or exhausted retries on malformed output) |

Error messages never include the API key or the full raw transcript.

## Prompt

The full system prompt lives in `backend/app/prompts/summarization_prompt.txt`
and is loaded at import time, not hardcoded in the route handler. It
instructs the model to:

1. Act as a customer-support conversation analyst.
2. Summarize in 1-3 sentences.
3. Extract short, factual key points - only details explicitly stated.
4. State the customer's exact request, never a vague category.
5. Classify sentiment against defined criteria for each of the four labels.
6. Classify resolution status against defined criteria for `resolved` /
   `unresolved` / `unclear`, explicitly forbidding guessing.
7. Decide `follow_up_required` independently of resolution status.
8. Generate 1-4 topic tags.
9. Never invent facts or assume unstated information.
10. Return only the structured schema.

This is paired with Groq's structured-output mode (`response_format:
json_schema`, built directly from the `ConversationSummary` Pydantic model),
so the model's response is constrained to the schema at the API level, not
just by instruction. Pydantic validates the response again on the way back
in regardless.

## Output Schema

| Field | Type | Description |
|---|---|---|
| `summary` | `str` | 1-3 sentence plain-language summary |
| `key_points` | `list[str]` | Short factual fragments |
| `customer_request` | `str` | Specifically what the customer wants/wanted |
| `sentiment` | `"positive" \| "neutral" \| "negative" \| "frustrated"` | Overall customer sentiment |
| `resolution_status` | `"resolved" \| "unresolved" \| "unclear"` | Whether the issue was handled |
| `follow_up_required` | `bool` | Whether future action is still needed (independent of resolution) |
| `topic_tags` | `list[str]` (1-4 items) | Short tags for routing/reporting |

**Why `resolution_status` instead of a boolean `resolved`:** a boolean
`resolved: false` can't distinguish "definitely still open" from "the
transcript just doesn't say" - collapsing those loses information a support
team actually needs. `follow_up_required` is a separate field because the two
are genuinely independent: a technician visit scheduled for tomorrow makes a
conversation `resolved` (a visit was successfully booked) *and*
`follow_up_required: true`.

## Testing

### Backend unit tests (no real API key needed)

```bash
cd backend
pytest -v
```

21 tests in `backend/tests/test_summarization.py`, covering:

- Schema validation (valid data, invalid sentiment/status, missing fields,
  empty `key_points`, too many `topic_tags`)
- Request validation (empty/whitespace transcripts, transcript over/at the
  10,000-character limit)
- Service-layer retry logic against a mocked Groq client (transient failure
  then success, exhausted retries, invalid schema after retries)
- Fail-fast behavior on invalid API keys (no wasted retries)
- That error messages never leak the API key

### 20-conversation evaluation suite (requires a real GROQ_API_KEY)

```bash
python run_conversation_suite.py
```

Sends every transcript in `test_data/test_conversations.json` to the real
Groq API and checks the response parses and validates against the schema,
plus that `sentiment`, `resolution_status`, and `follow_up_required` match
hand-labeled expected values. `summary`, `key_points`, and `customer_request`
are not checked for exact string matches, since equivalent summaries can be
phrased differently. Results are written to `results/test_results.json`.

The 20 conversations cover delayed orders, refunds, cancellations, duplicate
charges, wrong/damaged products, account issues, payment failures, address
changes, product questions, complaints, technical problems, shipping
questions, discounts, exchanges, missing items, positive feedback, warranty
issues, and a deliberately ambiguous conversation (expects
`resolution_status: "unclear"`) - across chat and call formats, all four
sentiment labels, and all three resolution statuses.

### Frontend build

```bash
cd frontend
npm run build
```

## Test & Verification Results

Everything below was actually run, not just written:

- **Backend unit tests:** `pytest -v` → **21/21 passed.**
- **Live backend smoke test** (`uvicorn` started for real, hit with `curl`):
  `/health` → 200; empty transcript → 422; transcript over 10,000 chars →
  422; missing/invalid `GROQ_API_KEY` → 502 with a safe error message; CORS
  preflight from `http://localhost:5173` → allowed; CORS from a disallowed
  origin → rejected with `400 Disallowed CORS origin`.
- **Full happy-path flow**, verified end-to-end through the real FastAPI app
  (`TestClient`) with a mocked-but-realistic Groq response: request → Pydantic
  validation → service layer → structured-output request → response
  validation → 200 with the exact JSON shape the frontend expects.
- **Frontend build:** `npm run build` → succeeded, no errors.
- **Frontend/backend integration:** simulated the exact fetch logic in
  `frontend/src/services/api.js` against the live backend and confirmed it
  correctly turns a 502 into "we couldn't reach the summarization service"
  and a 422 into "please enter a valid conversation" - i.e. the error-mapping
  path was exercised against real HTTP responses, not just unit-tested in isolation.

**What was not run, and why:** the 20-conversation suite
(`run_conversation_suite.py`) against the *real* Groq API with a real key.
This sandbox's network egress is restricted to a fixed allowlist that does
not include `api.groq.com` - confirmed directly (`curl -sI
https://api.groq.com/openai/v1/models` returns `403 host_not_allowed` from
the egress proxy, not from Groq itself). The backend's own error handling
correctly classified this as an authentication/permission failure and
returned a clean 502, which is a good sign for how it'll behave on a real
bad key - but it's not the same as a verified real API call. Run
`python run_conversation_suite.py` from a machine with real internet access
and a valid key to get real results; it will populate
`results/test_results.json`.

## Security

- The Groq API key is read only from the `GROQ_API_KEY` environment variable
  (via `backend/.env`, loaded with `python-dotenv`) - never hardcoded, never
  sent to or read by the frontend.
- `.env` and `*.env` are excluded from Git via `.gitignore`; only
  `backend/.env.example` and `frontend/.env.example` (placeholders only) are committed.
- CORS is restricted to `http://localhost:5173` and `http://127.0.0.1:5173`,
  not `*`.
- Error messages returned to the client never include the API key or the
  full raw transcript.
- Backend logs record request metadata (transcript length, retry attempts,
  success/failure) but never the API key or transcript content.
- `results/test_results.json` (which contains real transcript content once
  generated) is gitignored by default.
- No transcript data is persisted anywhere by the API itself; each request
  is stateless.

## Future Improvements

Not implemented, but worth considering later:

- PII redaction before sending transcripts to the model
- Batch summarization for offline/bulk processing
- A human-review queue for `frustrated` sentiment or low-confidence outputs
- Persistent storage of summaries (a database)
- Authentication on the API endpoint
- Monitoring/alerting on API error rates and latency
- An evaluation dashboard for the 20+ conversation suite over time
