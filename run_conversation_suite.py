"""
Runs every conversation in test_data/test_conversations.json through the real
Groq API, validates the response, and writes results/test_results.json.

This requires a real GROQ_API_KEY (see backend/.env.example) and network
access to https://api.groq.com - it makes real API calls.

Usage (from repo root):
    cd backend && pip install -r requirements.txt
    export GROQ_API_KEY=gsk_...   # or put it in backend/.env
    cd .. && python run_conversation_suite.py
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent / "backend" / ".env")

from app.services.summarizer import SummarizationError, summarize_conversation  # noqa: E402

ROOT = Path(__file__).resolve().parent
TEST_DATA_PATH = ROOT / "test_data" / "test_conversations.json"
RESULTS_PATH = ROOT / "results" / "test_results.json"


def check_semantic_match(expected: dict, actual) -> list[str]:
    """Compare model output against the hand-labeled expected values."""
    mismatches = []
    for field in ("sentiment", "resolution_status", "follow_up_required"):
        expected_value = expected.get(field)
        actual_value = getattr(actual, field)
        if expected_value is not None and expected_value != actual_value:
            mismatches.append(f"{field}: expected {expected_value!r}, got {actual_value!r}")
    return mismatches


def run() -> int:
    conversations = json.loads(TEST_DATA_PATH.read_text(encoding="utf-8"))
    results = []
    passed = 0

    for convo in conversations:
        entry = {
            "id": convo["id"],
            "category": convo["category"],
            "format": convo["format"],
        }
        try:
            summary = summarize_conversation(convo["transcript"])
        except SummarizationError as exc:
            entry.update({"status": "FAIL", "error": str(exc)})
            results.append(entry)
            print(f"[{convo['id']:>2}] {convo['category']:<30} FAIL - {exc}")
            continue

        mismatches = check_semantic_match(convo.get("expected", {}), summary)
        # Structural checks beyond "did we get a 200" - required fields, types,
        # and allowed values are already enforced by ConversationSummary itself
        # (Pydantic raises if any of that is wrong), so reaching this point
        # means the schema, types, and allowed-value checks all passed.
        status = "PASS" if not mismatches else "FAIL"
        if status == "PASS":
            passed += 1

        entry.update(
            {
                "status": status,
                "output": summary.model_dump(),
                "semantic_mismatches": mismatches,
            }
        )
        results.append(entry)
        print(f"[{convo['id']:>2}] {convo['category']:<30} {status}"
              + (f" - {mismatches}" if mismatches else ""))

        time.sleep(0.5)  # be polite to rate limits

    RESULTS_PATH.parent.mkdir(exist_ok=True)
    RESULTS_PATH.write_text(json.dumps({
        "total": len(conversations),
        "passed": passed,
        "failed": len(conversations) - passed,
        "results": results,
    }, indent=2), encoding="utf-8")

    print(f"\n{passed}/{len(conversations)} passed. Full results written to {RESULTS_PATH}")
    return 0 if passed == len(conversations) else 1


if __name__ == "__main__":
    raise SystemExit(run())
