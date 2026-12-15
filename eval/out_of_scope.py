"""Check how /chat handles out-of-scope questions.

Every question in eval/out_of_scope_questions.csv is sent to POST /chat
in-process (FastAPI TestClient) with the bundled intent model. No RAG index
is loaded, so no LLM is called and the result is deterministic:

    uv run python -m eval.out_of_scope

Prints a Markdown table: intent, confidence, route, and result per question.
A question is declined when /chat answers with route `out_of_scope`;
`clarification` asks the participant to rephrase and does not answer either.
The results are in the README, section "Out-of-scope questions".
"""

import argparse
import csv
import os
import uuid
from pathlib import Path

# Set before the app reads its settings: no RAG index, so no LLM call.
os.environ["CHROMA_DIR"] = "/nonexistent/rag-index"
os.environ.setdefault("INTERNAL_API_KEY", "eval-local-key")  # pragma: allowlist secret
os.environ.setdefault("ENVIRONMENT", "local")

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402

QUESTIONS = Path(__file__).with_name("out_of_scope_questions.csv")

# What the back-end sends when the participant is not on an event page.
EMPTY_CONTEXT = {"current_event": None, "registered_events": [], "upcoming_events": []}

RESULT = {
    "out_of_scope": "Declined",
    "clarification": "Asked to rephrase",
}


def _read_questions(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    args = parser.parse_args()

    rows = _read_questions(args.questions)
    settings = get_settings()
    headers = {"X-API-Key": settings.internal_api_key.get_secret_value()}

    print("| # | Category | Question | Intent (confidence) | Route | Result |")
    print("|---|---|---|---|---|---|")
    counts: dict[str, int] = {}
    with TestClient(create_app()) as client:
        for i, row in enumerate(rows, 1):
            response = client.post(
                "/chat",
                headers=headers,
                json={
                    "message": row["question"],
                    "channel": "web",
                    "session_id": f"web_{uuid.uuid4()}",
                    "event_context": EMPTY_CONTEXT,
                },
            )
            response.raise_for_status()
            body = response.json()
            result = RESULT.get(body["route"], "Wrong route")
            counts[result] = counts.get(result, 0) + 1
            print(
                f"| {i} | {row['category']} | {row['question']} "
                f"| `{body['intent']}` ({body['confidence']:.2f}) "
                f"| `{body['route']}` | {result} |"
            )

    summary = ", ".join(f"{name} {n}" for name, n in counts.items())
    print(f"\n{len(rows)} questions: {summary}")


if __name__ == "__main__":
    main()
