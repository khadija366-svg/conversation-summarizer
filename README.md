# AI Conversation Summarizer

Turn customer support conversations into concise, structured, actionable insights using AI.

**Live app:** https://conversation-summarizer-mu.vercel.app

Paste a raw call/chat transcript and get back a structured summary: a short plain-language summary, key factual points, the customer's specific request, sentiment, resolution status, whether follow-up is required, and topic tags — all as validated JSON.

## How it works

1. The user pastes a transcript into the frontend
2. The frontend sends it to the backend API
3. The backend sends it to Groq's `openai/gpt-oss-120b` model with a structured-output schema
4. The response is validated against a Pydantic schema before being returned
5. The frontend renders the structured result

```
Frontend (React + Vite)  →  Backend (FastAPI)  →  Groq API
     Vercel                   FastAPI Cloud
```

## Tech stack

- **Frontend:** React, Vite
- **Backend:** FastAPI, Pydantic, `openai` SDK (pointed at Groq's OpenAI-compatible endpoint)
- **AI Model:** `openai/gpt-oss-120b` via [Groq](https://groq.com)
- **Hosting:** Frontend on [Vercel](https://vercel.com), backend on [FastAPI Cloud](https://fastapicloud.com)

## Features

- Structured JSON output enforced two ways: Groq's structured-outputs schema (model-side) and Pydantic validation (server-side)
- Input validation on both frontend and backend (rejects empty/too-short/too-long transcripts before calling the AI)
- Accurate error handling — distinguishes content errors (bad input) from service errors (rate limits, timeouts, outages), each with its own HTTP status code and a clear user-facing message
- 20+ documented test cases with real transcripts and verified outputs (see [`docs/`](docs/))

## Project structure

```
conversation-summarizer/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app, CORS config
│   │   ├── routers/conversation.py  # POST /api/conversations/summarize
│   │   ├── services/summarizer.py   # Groq API call, retry logic
│   │   ├── schemas/conversation.py  # Request/response validation
│   │   └── prompts/summarization_prompt.txt
│   ├── requirements.txt
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   └── services/api.js          # API client, error handling
│   └── package.json
├── docs/
│   └── ai-summarization-test-cases.md
└── README.md
```

## Running locally

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# edit .env and add your GROQ_API_KEY (get one at https://console.groq.com)
uvicorn app.main:app --reload
```

Backend runs at `http://127.0.0.1:8000`.

### Frontend

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Frontend runs at `http://localhost:5173`.

## Environment variables

**Backend** (`backend/.env`):

| Variable | Description |
|---|---|
| `GROQ_API_KEY` | Your Groq API key |
| `GROQ_MODEL` | Model to use (default: `openai/gpt-oss-120b`) |

**Frontend** (`frontend/.env`):

| Variable | Description |
|---|---|
| `VITE_API_BASE_URL` | Backend API URL (default: `http://127.0.0.1:8000` locally) |

## Deployment

- **Backend:** deployed to FastAPI Cloud via `fastapi cloud deploy` from the `backend/` directory. Environment variables are set in the FastAPI Cloud dashboard.
- **Frontend:** deployed to Vercel, auto-redeploys on every push to `main`. Root directory set to `frontend/`, with `VITE_API_BASE_URL` set in Vercel's environment variables to point at the live backend.
- CORS on the backend (`main.py`) explicitly allow-lists the deployed frontend domain.

## Testing

`docs/ai-summarization-test-cases.md` contains the exact system prompt used and 20 real transcripts covering a range of sentiments, resolution outcomes, and support topics, each with the actual live-tested output and a pass/fail assessment.

## API

**POST** `/api/conversations/summarize`

Request body:
```json
{ "transcript": "Customer: ... Agent: ..." }
```

Response:
```json
{
  "summary": "string",
  "key_points": ["string"],
  "customer_request": "string",
  "sentiment": "positive | neutral | negative | frustrated",
  "resolution_status": "resolved | unresolved | unclear",
  "follow_up_required": true,
  "topic_tags": ["string"]
}
```

Transcript length is limited to 20–10,000 characters; requests outside that range return `422` before reaching the AI model.
