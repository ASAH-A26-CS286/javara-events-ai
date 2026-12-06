"""RAG for the info_javara intent: retrieval and prompt building.

The index is a ChromaDB folder built by `python -m rag.build_index` and copied
into the image (settings.chroma_dir), so startup never embeds documents.
Questions must be embedded with the same model as the documents; the model
name is stored in the collection metadata and checked when the index opens.

Answer flow (answer_question(), called by /chat for info_javara):
  no index / embedding fails -> busy template (fallback_used)
  retrieve() -> no relevant chunk? -> no_answer(), no LLM call
             -> build_rag_prompt() -> SLM -> Gemini -> busy template
                                      each output goes through finalize_answer()
finalize_answer() cleans the text for plain-text channels and appends the
invitation to the nearest event. That line is built here from the BE event
context, not by the LLM, so event titles and dates are never invented.
"""

import asyncio
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from string import Template

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.config import Settings as ChromaSettings
from chromadb.errors import NotFoundError

from app.core.config import Settings
from app.core.dates import format_wib
from app.prompts import load_text, load_yaml
from app.providers import gemini, slm
from app.schemas.chat import EventContext, UpcomingEventItem
from app.services.fallback import Step, run_with_fallback

logger = logging.getLogger(__name__)

COLLECTION_NAME = "javara_kb"
PROMPT_FILE = "rag_v1.txt"
FEWSHOT_FILE = "rag_fewshot_v1.yaml"
PROMPT_VERSION = "rag_v1"

# The prompt asks the LLM to answer with exactly this when the context has no answer.
NO_ANSWER_MARKER = "[TIDAK_TAHU]"
MAX_REPLY_CHARS = 1000  # /chat reply limit in the API contract

NO_ANSWER_REPLY = (
    "Maaf, saya belum punya informasi tentang hal itu. Untuk pertanyaan ini, "
    "silakan hubungi admin Javara."
)
# Last step of the chain: no index, embedding failed, or every LLM failed.
BUSY_REPLY = (
    "Maaf, layanan informasi Javara sedang sibuk sehingga pertanyaan Anda belum "
    "bisa dijawab sekarang. Silakan coba lagi beberapa saat lagi atau hubungi "
    "admin Javara."
)
TEMPLATE_MODEL = "template"

# One Settings object for every client: Chroma refuses a second client on the
# same path with different settings in one process.
_CHROMA_SETTINGS = ChromaSettings(anonymized_telemetry=False)


def open_client(path: Path) -> chromadb.ClientAPI:
    return chromadb.PersistentClient(path=str(path), settings=_CHROMA_SETTINGS)


# ----------------------------------------------------------------- index


class RagIndexError(RuntimeError):
    """The index is missing, empty, or was built with another embedding model."""


@dataclass(frozen=True)
class RetrievedChunk:
    id: str
    text: str
    title: str
    section: str
    source: str
    is_dummy: bool
    distance: float  # cosine distance: 0 = same direction, lower is closer


class RagIndex:
    def __init__(self, collection: Collection):
        self._collection = collection
        meta = collection.metadata or {}
        self.embedding_model: str | None = meta.get("embedding_model")
        self.kb_fingerprint: str | None = meta.get("kb_fingerprint")
        self.size = collection.count()

    @classmethod
    def open(cls, path: Path, embedding_model: str) -> "RagIndex":
        if not (path / "chroma.sqlite3").is_file():
            raise RagIndexError(f"no RAG index at {path}")
        try:
            collection = open_client(path).get_collection(
                COLLECTION_NAME, embedding_function=None
            )
        except NotFoundError as e:
            raise RagIndexError(
                f"collection {COLLECTION_NAME} not found in {path}"
            ) from e
        index = cls(collection)
        if index.embedding_model != embedding_model:
            raise RagIndexError(
                f"index was built with {index.embedding_model!r} but the service "
                f"embeds questions with {embedding_model!r}; rebuild the index"
            )
        if index.size == 0:
            raise RagIndexError(f"RAG index at {path} is empty")
        return index

    def search(self, vector: list[float], k: int) -> list[RetrievedChunk]:
        """Top-k chunks, closest first, without any distance cut-off."""
        result = self._collection.query(
            query_embeddings=[vector],
            n_results=min(k, self.size),
            include=["documents", "metadatas", "distances"],
        )
        ids = result["ids"][0]
        docs = (result["documents"] or [[]])[0]
        metas = (result["metadatas"] or [[]])[0]
        dists = (result["distances"] or [[]])[0]
        return [
            RetrievedChunk(
                id=chunk_id,
                text=doc or "",
                title=str(meta.get("title", "")),
                section=str(meta.get("section", "")),
                source=str(meta.get("source", "")),
                is_dummy=bool(meta.get("is_dummy", False)),
                distance=float(dist),
            )
            for chunk_id, doc, meta, dist in zip(ids, docs, metas, dists, strict=True)
        ]


def load_index(settings: Settings) -> RagIndex | None:
    """Open the index at startup; None (logged) when it is not usable."""
    try:
        index = RagIndex.open(settings.chroma_dir, settings.gemini_embedding_model)
    except (RagIndexError, ValueError) as e:
        logger.warning("RAG index not loaded: %s", e)
        return None
    logger.info(
        "RAG index loaded: %d chunks",
        index.size,
        extra={
            "chunks": index.size,
            "embedding_model": index.embedding_model,
            "kb_fingerprint": index.kb_fingerprint,
        },
    )
    return index


async def retrieve(
    index: RagIndex,
    question: str,
    *,
    k: int,
    max_distance: float,
    timeout: float,
) -> list[RetrievedChunk]:
    """Embed the question and return the relevant chunks, closest first.

    Raises gemini.ProviderError or TimeoutError when the question cannot be
    embedded; the caller answers with the template then (no SLM path exists
    without an embedding).
    """
    async with asyncio.timeout(timeout):
        [vector] = await gemini.embed([question], task_type="RETRIEVAL_QUERY")
    hits = await asyncio.to_thread(index.search, vector, k)
    return [hit for hit in hits if hit.distance <= max_distance]


# ---------------------------------------------------------------- prompt


def _escape_tags(text: str) -> str:
    # The question sits inside <pertanyaan> tags; keep it from closing them.
    return text.replace("<", "‹").replace(">", "›")


def format_context(texts: list[str]) -> str:
    return "\n\n".join(f"[{i}] {text.strip()}" for i, text in enumerate(texts, start=1))


def _format_examples(fewshot: dict) -> str:
    blocks = []
    for i, ex in enumerate(fewshot["examples"], start=1):
        blocks.append(
            f'<contoh nomor="{i}">\n'
            f"<konteks>\n{format_context(ex['konteks'])}\n</konteks>\n"
            f"<pertanyaan>{ex['pertanyaan'].strip()}</pertanyaan>\n"
            f"Jawaban: {ex['jawaban'].strip()}\n"
            f"</contoh>"
        )
    return "\n\n".join(blocks)


def build_rag_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    """One prompt string, used unchanged for the SLM and for Gemini."""
    template = Template(load_text(PROMPT_FILE))
    return template.substitute(
        no_answer=NO_ANSWER_MARKER,
        examples=_format_examples(load_yaml(FEWSHOT_FILE)),
        context=format_context([c.text for c in chunks]),
        question=_escape_tags(question.strip()),
    )


# ---------------------------------------------------------------- answer


class RagAnswerRejected(ValueError):
    """LLM output is unusable (empty after cleaning); the chain moves on."""


@dataclass(frozen=True)
class RagAnswer:
    reply: str
    answered: bool  # False when the knowledge base had no answer


_ECHO_PREFIX = re.compile(r"^\s*jawaban\s*:\s*", re.IGNORECASE)
_PROMPT_TAGS = re.compile(
    r"</?(contoh|konteks|pertanyaan|jawaban)\b[^>]*>", re.IGNORECASE
)
# [ \t] rather than \s: \s would also eat the blank line before the mark.
_HEADING_MARKS = re.compile(r"^[ \t]{0,3}#{1,6}[ \t]+", re.MULTILINE)
_BULLET_MARKS = re.compile(r"^[ \t]*[*•][ \t]+", re.MULTILINE)
_CITATIONS = re.compile(r"\s*\[\d+(?:\s*,\s*\d+)*\]")
_BLANK_LINES = re.compile(r"\n{3,}")
_SENTENCE_END = re.compile(r"[.!?](?=\s|$)")


def clean_llm_text(raw: str) -> str:
    """Plain text for Telegram/web: no Markdown, no prompt tags, no [n] citations."""
    text = _PROMPT_TAGS.sub("", raw)
    text = _ECHO_PREFIX.sub("", text.strip())
    text = text.replace("```", "").replace("`", "")
    text = text.replace("**", "").replace("__", "")
    text = _HEADING_MARKS.sub("", text)
    text = _BULLET_MARKS.sub("- ", text)
    text = _CITATIONS.sub("", text)
    text = "\n".join(line.rstrip() for line in text.splitlines())
    return _BLANK_LINES.sub("\n\n", text).strip()


def _truncate(text: str, limit: int) -> str:
    """Cut at the last sentence end that fits; fall back to a word boundary."""
    if len(text) <= limit:
        return text
    head = text[:limit]
    ends = [m.end() for m in _SENTENCE_END.finditer(head)]
    if ends and ends[-1] >= limit // 2:
        return head[: ends[-1]]
    return head[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"


def _nearest_event(context: EventContext) -> tuple[UpcomingEventItem | None, bool]:
    """Nearest upcoming event at Javara Store Kemang, else the nearest one at all."""
    events = context.upcoming_events
    for event in events:
        if event.location_name and "kemang" in event.location_name.casefold():
            return event, True
    return (events[0], False) if events else (None, False)


def closing_invitation(context: EventContext) -> str:
    event, at_kemang = _nearest_event(context)
    if event is None:
        return (
            "Yuk, mampir ke Javara Store Kemang dan pantau event terbaru kami "
            "di halaman event website Javara."
        )
    where = "di Javara Store Kemang" if at_kemang else "Javara"
    line = f"Yuk, ikuti juga event terdekat {where}: {event.title}"
    when = format_wib(event.scheduled_at)
    if when:
        line += f" pada {when}"
    line += "."
    if event.registration_url:
        line += f" Daftar di {event.registration_url}"
    return line


def _with_invitation(body: str, context: EventContext) -> str:
    invitation = closing_invitation(context)
    body = _truncate(body, MAX_REPLY_CHARS - len(invitation) - 2)
    return f"{body}\n\n{invitation}"


def no_answer(context: EventContext) -> RagAnswer:
    """Reply when the knowledge base has nothing relevant; no LLM involved."""
    return RagAnswer(_with_invitation(NO_ANSWER_REPLY, context), answered=False)


def finalize_answer(raw: str, context: EventContext) -> RagAnswer:
    """Turn raw LLM output into the /chat reply. Raises RagAnswerRejected if unusable."""
    # Small models sometimes drop the brackets or add text around the marker.
    if NO_ANSWER_MARKER.strip("[]") in raw.upper():
        return no_answer(context)
    text = clean_llm_text(raw)
    if not text:
        raise RagAnswerRejected("empty answer")
    return RagAnswer(_with_invitation(text, context), answered=True)


def busy_answer(context: EventContext) -> RagAnswer:
    return RagAnswer(_with_invitation(BUSY_REPLY, context), answered=False)


# ----------------------------------------------------------------- chain


@dataclass(frozen=True)
class RagResult:
    reply: str
    model_used: str  # SLM tag, Gemini model, or "template"
    fallback_used: bool
    answered: bool


async def answer_question(
    question: str,
    context: EventContext,
    index: RagIndex | None,
    settings: Settings,
    *,
    deadline: float,
) -> RagResult:
    """Answer an info_javara question within `deadline` seconds.

    Never raises for provider problems: every failure ends in the busy
    template with fallback_used=True, as the API contract requires for
    route "rag".
    """
    loop = asyncio.get_running_loop()
    ends_at = loop.time() + deadline

    def busy(reason: str) -> RagResult:
        logger.warning(
            "rag: %s, using template", reason, extra={"op": "rag", "reason": reason}
        )
        return RagResult(busy_answer(context).reply, TEMPLATE_MODEL, True, False)

    if index is None:
        return busy("index not loaded")
    try:
        hits = await retrieve(
            index,
            question,
            k=settings.rag_top_k,
            max_distance=settings.rag_max_distance,
            timeout=max(
                0.0, min(settings.rag_embed_timeout_seconds, ends_at - loop.time())
            ),
        )
    # Embedding error, quota, timeout, or a Chroma failure: no SLM path
    # exists without retrieval, so answer with the template.
    except Exception as e:  # noqa: BLE001
        return busy(f"retrieval failed: {type(e).__name__}: {e}")

    if not hits:
        # Designed outcome, not a failure: nothing relevant in the KB.
        logger.info("rag: no relevant chunk", extra={"op": "rag", "hits": 0})
        return RagResult(no_answer(context).reply, TEMPLATE_MODEL, False, False)

    prompt = build_rag_prompt(question, hits)

    async def via_slm() -> RagAnswer:
        raw = await slm.generate(prompt, timeout=settings.rag_slm_timeout_seconds)
        return finalize_answer(raw, context)

    async def via_gemini() -> RagAnswer:
        raw = await gemini.generate_text(
            prompt, timeout=settings.rag_gemini_timeout_seconds
        )
        return finalize_answer(raw, context)

    steps: list[Step[RagAnswer]] = []
    if slm.is_configured():
        steps.append(
            Step(settings.slm_model, via_slm, settings.rag_slm_timeout_seconds)
        )
    steps.append(
        Step(settings.gemini_model, via_gemini, settings.rag_gemini_timeout_seconds)
    )
    result = await run_with_fallback(
        "rag_answer",
        steps,
        final=lambda: busy_answer(context),
        final_name=TEMPLATE_MODEL,
        deadline=max(0.0, ends_at - loop.time()),
    )
    logger.info(
        "rag: answered by %s",
        result.model_used,
        extra={
            "op": "rag",
            "hits": len(hits),
            "best_distance": round(hits[0].distance, 3),
            "model_used": result.model_used,
            "fallback_used": result.fallback_used,
            "answered": result.value.answered,
        },
    )
    return RagResult(
        result.value.reply,
        result.model_used,
        result.fallback_used,
        result.value.answered,
    )
