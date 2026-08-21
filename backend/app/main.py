import logging

from dotenv import load_dotenv

load_dotenv()  # picks up GROQ_API_KEY / GROQ_MODEL from backend/.env

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.routers import conversation

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="Conversation Summarizer API",
    description="Summarizes customer support conversations into structured JSON using Groq's API.",
    version="1.0.0",
)

# Allow only the Vite dev server to call the API during local development -
# deliberately not "*", since this API is meant to be called by our own
# frontend, not any origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "https://conversation-summarizer-osy6dt6id-khadija25.vercel.app" , "https://conversation-summarizer-mu.vercel.app",],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(conversation.router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Normalize Pydantic's automatic validation-error shape to match the rest
    of the API: {"detail": "<single readable message>"}. Without this,
    FastAPI returns {"detail": [{"type": ..., "msg": ..., ...}]} - a list
    of error objects the frontend can't render directly, so
    ConversationRequest's length-validation messages (e.g. "too short",
    "too long") would silently fail to reach the user.
    """
    errors = exc.errors()
    if errors:
        # Pydantic v2 prefixes custom ValueError messages with "Value error, ".
        message = errors[0].get("msg", "Invalid request.")
        message = message.removeprefix("Value error, ")
    else:
        message = "Invalid request."
    return JSONResponse(status_code=422, content={"detail": message})


@app.get("/health")
def health() -> dict:
    """
    Liveness check for the backend process itself. Deliberately does NOT
    call Groq on every request - that would add latency/cost to a check
    that's meant to be cheap and frequent. Groq-specific failures surface
    on the actual summarize endpoint instead.
    """
    return {"status": "ok", "service": "conversation-summarizer-api"}