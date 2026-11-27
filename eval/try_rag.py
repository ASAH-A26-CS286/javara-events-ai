"""Run the RAG prompt end to end on a list of questions.

The prompt is identical for every provider, so Gemini and SLM candidates can be
compared on the same retrieval results:

    uv run python -m eval.try_rag --provider gemini
    uv run python -m eval.try_rag --provider ollama --model qwen2.5:3b --cpu
    uv run python -m eval.try_rag --provider ollama --model gemma3:4b --cpu --out eval/out/gemma.csv

`--cpu` forces Ollama to run on CPU (num_gpu 0), like Cloud Run. The Ollama URL
defaults to http://localhost:11434; this script calls it without an ID token,
so it only talks to a local Ollama, not to the private Cloud Run service.
"""

import argparse
import asyncio
import csv
import time
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.providers import gemini
from app.schemas.chat import EventContext
from app.services import rag

# Fixed event context so the closing invitation is visible in every answer.
DEMO_CONTEXT = EventContext(
    upcoming_events=[
        {
            "id": "evt_001",
            "title": "Workshop Fermentasi Pangan Nusantara",
            "scheduled_at": "2026-12-05T03:00:00Z",
            "location_name": "Javara Store Kemang, Jakarta Selatan",
            "registration_url": "https://javara-events.web.app/events/evt_001",
        }
    ]
)


def _read_questions(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [q.strip() for q in lines if q.strip() and not q.lstrip().startswith("#")]


async def _ollama(prompt: str, model: str, url: str, cpu: bool) -> str:
    options: dict = {"temperature": 0.2, "num_ctx": 4096}
    if cpu:
        options["num_gpu"] = 0
    async with httpx.AsyncClient(timeout=180) as client:
        response = await client.post(
            f"{url.rstrip('/')}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": options,
            },
        )
        response.raise_for_status()
        return response.json()["response"]


async def _answer(args, index: rag.RagIndex, question: str) -> dict:
    settings = get_settings()
    hits = await rag.retrieve(
        index,
        question,
        k=settings.rag_top_k,
        max_distance=settings.rag_max_distance,
        timeout=15,  # generous: this measures generation, not the /chat budget
    )
    row = {
        "question": question,
        "provider": args.provider,
        "model": args.model or settings.gemini_model,
        "hits": " ".join(f"{h.id}:{h.distance:.2f}" for h in hits),
        "latency_s": 0.0,
        "answered": False,
        "raw": "",
        "reply": "",
    }
    if not hits:
        row["reply"] = rag.no_answer(DEMO_CONTEXT).reply
        row["raw"] = "(no relevant chunk: LLM not called)"
        return row

    prompt = rag.build_rag_prompt(question, hits)
    if args.show_prompt:
        print(prompt)
    started = time.perf_counter()
    if args.provider == "gemini":
        raw = await gemini.generate_text(prompt)
    else:
        raw = await _ollama(prompt, args.model, args.ollama_url, args.cpu)
    row["latency_s"] = round(time.perf_counter() - started, 2)
    row["raw"] = raw.strip()
    try:
        answer = rag.finalize_answer(raw, DEMO_CONTEXT)
        row["answered"], row["reply"] = answer.answered, answer.reply
    except rag.RagAnswerRejected as e:
        row["reply"] = f"(rejected: {e})"
    return row


async def _run(args) -> list[dict]:
    settings = get_settings()
    index = rag.RagIndex.open(args.index, settings.gemini_embedding_model)
    rows = []
    for question in _read_questions(args.questions):
        row = await _answer(args, index, question)
        rows.append(row)
        print(f"\n? {row['question']}")
        print(f"  hits   : {row['hits'] or '-'}")
        print(f"  raw    : {row['raw']}")
        print(f"  reply  : {row['reply']}".replace("\n", "\n           "))
        print(f"  {row['model']} · {row['latency_s']} s · answered={row['answered']}")
    return rows


def main() -> None:
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--provider", choices=["gemini", "ollama"], default="gemini")
    parser.add_argument("--model", help="Ollama model tag, e.g. qwen2.5:3b")
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--cpu", action="store_true", help="force Ollama onto the CPU")
    parser.add_argument("--questions", type=Path, default=Path("eval/rag_smoke.txt"))
    parser.add_argument("--index", type=Path, default=settings.chroma_dir)
    parser.add_argument("--out", type=Path, help="also write the results as CSV")
    parser.add_argument("--show-prompt", action="store_true")
    args = parser.parse_args()
    if args.provider == "ollama" and not args.model:
        parser.error("--model is required with --provider ollama")

    rows = asyncio.run(_run(args))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()
