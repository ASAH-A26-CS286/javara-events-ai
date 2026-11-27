"""Inspect retrieval for one question: top-k chunks with their distances.

    uv run python -m rag.query "jam buka toko kemang" --k 3

Chunks above RAG_MAX_DISTANCE are marked; /chat would not send them to the
LLM. Use this to calibrate RAG_MAX_DISTANCE on the real knowledge base.
"""

import argparse
import asyncio
from pathlib import Path

from app.core.config import get_settings
from app.providers import gemini
from app.services.rag import RagIndex


async def _query(index: RagIndex, question: str, k: int) -> list:
    [vector] = await gemini.embed([question], task_type="RETRIEVAL_QUERY")
    return index.search(vector, k)


def main() -> None:
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("question")
    parser.add_argument("--k", type=int, default=settings.rag_top_k)
    parser.add_argument("--index", type=Path, default=settings.chroma_dir)
    args = parser.parse_args()

    index = RagIndex.open(args.index, settings.gemini_embedding_model)
    hits = asyncio.run(_query(index, args.question, args.k))
    print(f"? {args.question}  (max distance {settings.rag_max_distance})")
    for hit in hits:
        mark = "  " if hit.distance <= settings.rag_max_distance else "✗ "
        first_line = hit.text.splitlines()[0]
        print(f"{mark}{hit.distance:.3f}  {hit.id:<28} {first_line}")


if __name__ == "__main__":
    main()
