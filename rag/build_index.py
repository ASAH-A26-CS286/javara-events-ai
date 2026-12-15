"""Build the RAG index: knowledge base -> chunks -> Gemini embeddings -> ChromaDB.

Run it where GEMINI_API_KEY is available (laptop or CI), before building the
image; the Dockerfile copies the result, so the container never embeds
documents at startup.

    uv run python -m rag.build_index --kb ../javara-events-data/data/knowledge-base --out rag/chroma

Rebuilding replaces the collection, so the index always matches the KB
folder exactly.
"""

import argparse
import asyncio
import hashlib
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from pathlib import Path

from app.core.config import get_settings
from app.providers import gemini
from app.services.rag import COLLECTION_NAME, open_client
from rag.kb import MAX_CHARS, Chunk, chunk_documents, load_documents

EmbedFn = Callable[[list[str]], Awaitable[list[list[float]]]]

_ADD_BATCH = 500


def kb_fingerprint(chunks: list[Chunk]) -> str:
    """Short hash of the chunk ids and texts; tells which KB version an index holds."""
    digest = hashlib.sha256()
    for chunk in chunks:
        digest.update(chunk.id.encode())
        digest.update(b"\0")
        digest.update(chunk.text.encode())
        digest.update(b"\0")
    return digest.hexdigest()[:12]


async def _embed_documents(texts: list[str]) -> list[list[float]]:
    return await gemini.embed(texts, task_type="RETRIEVAL_DOCUMENT")


async def build_index(
    chunks: list[Chunk],
    out_dir: Path,
    *,
    embedding_model: str,
    embed: EmbedFn = _embed_documents,
    max_chars: int = MAX_CHARS,
) -> dict:
    """Embed the chunks and (re)create the collection in out_dir. Returns its metadata."""
    if not chunks:
        raise ValueError("no chunks to index")
    ids = [c.id for c in chunks]
    if len(set(ids)) != len(ids):
        raise ValueError("chunk ids are not unique")

    # Embed first: if Gemini fails, the existing index is left untouched.
    vectors = await embed([c.text for c in chunks])
    if len(vectors) != len(chunks):
        raise ValueError("embedding count does not match chunk count")

    metadata = {
        "embedding_model": embedding_model,
        "kb_fingerprint": kb_fingerprint(chunks),
        "chunk_count": len(chunks),
        "dummy_chunk_count": sum(c.is_dummy for c in chunks),
        "chunk_max_chars": max_chars,
        "built_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    client = open_client(out_dir)
    if COLLECTION_NAME in {c.name for c in client.list_collections()}:
        client.delete_collection(COLLECTION_NAME)
    collection = client.create_collection(
        COLLECTION_NAME,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}},
        metadata=metadata,
    )
    for start in range(0, len(chunks), _ADD_BATCH):
        batch = chunks[start : start + _ADD_BATCH]
        collection.add(
            ids=[c.id for c in batch],
            documents=[c.text for c in batch],
            metadatas=[c.metadata() for c in batch],
            embeddings=vectors[start : start + _ADD_BATCH],
        )
    return metadata


def _dir_size_kb(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) // 1024


def main() -> None:
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--kb",
        type=Path,
        default=Path("../javara-events-data/data/knowledge-base"),
        help="knowledge base folder (default: a javara-events-data checkout next to this repo)",
    )
    parser.add_argument(
        "--out", type=Path, default=settings.chroma_dir, help="index folder"
    )
    parser.add_argument(
        "--max-chars", type=int, default=MAX_CHARS, help="max chunk length"
    )
    args = parser.parse_args()

    docs = load_documents(args.kb)
    chunks = chunk_documents(docs, args.max_chars)
    print(f"{len(docs)} documents -> {len(chunks)} chunks")
    for doc in docs:
        count = sum(c.doc_id == doc.doc_id for c in chunks)
        label = " [dummy]" if doc.is_dummy else ""
        print(f"  {doc.doc_id}: {count} chunks{label}  ({doc.source})")
    lengths = [len(c.text) for c in chunks]
    print(f"chunk length: avg {sum(lengths) // len(lengths)}, max {max(lengths)} chars")

    print(f"embedding with {settings.gemini_embedding_model} ...")
    meta = asyncio.run(
        build_index(
            chunks,
            args.out,
            embedding_model=settings.gemini_embedding_model,
            max_chars=args.max_chars,
        )
    )
    print(f"index written to {args.out} ({_dir_size_kb(args.out)} KB)")
    for key, value in meta.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
