"""Knowledge base loading and chunking. Build time only.

One Markdown file per document, with YAML front matter (format in rag/README.md):

    ---
    title: Javara Store Kemang
    source: https://javara.co.id/...
    is_dummy: false
    category: toko
    ---
    ## Jam buka
    ...

Chunks follow the headings: a section is split by paragraph only when it is
longer than `max_chars`, and the next chunk then repeats the last sentence of
the previous one. Every chunk text starts with "<title> — <section>" so a chunk
read alone (by the embedder or the LLM) still says what it is about.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

MAX_CHARS = 600
OVERLAP_MAX_CHARS = 200

_FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class KnowledgeBaseError(ValueError):
    """A knowledge base file is missing required metadata or content."""


@dataclass(frozen=True)
class Document:
    doc_id: str  # file name without extension
    title: str
    source: str
    is_dummy: bool
    category: str
    body: str


@dataclass(frozen=True)
class Chunk:
    id: str  # "<doc_id>#<n>", stable across rebuilds of the same KB
    text: str  # what is embedded and shown to the LLM
    doc_id: str
    title: str
    section: str
    source: str
    is_dummy: bool
    category: str

    def metadata(self) -> dict[str, str | bool]:
        return {
            "doc_id": self.doc_id,
            "title": self.title,
            "section": self.section,
            "source": self.source,
            "is_dummy": self.is_dummy,
            "category": self.category,
        }


# ---------------------------------------------------------------- loading


def parse_document(path: Path) -> Document:
    raw = path.read_text(encoding="utf-8")
    match = _FRONT_MATTER.match(raw)
    if not match:
        raise KnowledgeBaseError(f"{path.name}: missing YAML front matter")
    meta = yaml.safe_load(match.group(1)) or {}

    title = str(meta.get("title") or "").strip()
    source = str(meta.get("source") or "").strip()
    is_dummy = meta.get("is_dummy")
    if not title:
        raise KnowledgeBaseError(f"{path.name}: 'title' is required")
    if not source:
        raise KnowledgeBaseError(f"{path.name}: 'source' is required")
    if not isinstance(is_dummy, bool):
        raise KnowledgeBaseError(f"{path.name}: 'is_dummy' must be true or false")

    body = raw[match.end() :].strip()
    if not body:
        raise KnowledgeBaseError(f"{path.name}: document has no content")
    return Document(
        doc_id=path.stem,
        title=title,
        source=source,
        is_dummy=is_dummy,
        category=str(meta.get("category") or "").strip(),
        body=body,
    )


def load_documents(kb_dir: Path) -> list[Document]:
    paths = sorted(kb_dir.rglob("*.md"))
    # README-style files in the KB folder describe it; they are not content.
    paths = [p for p in paths if p.name.lower() != "readme.md"]
    if not paths:
        raise KnowledgeBaseError(f"no .md documents in {kb_dir}")
    docs = [parse_document(p) for p in paths]
    seen: set[str] = set()
    for doc in docs:
        if doc.doc_id in seen:
            raise KnowledgeBaseError(f"duplicate document name: {doc.doc_id}")
        seen.add(doc.doc_id)
    return docs


# --------------------------------------------------------------- chunking


def _sections(body: str) -> list[tuple[str, str]]:
    """Split the body at headings: [(heading, text)]. Text before the first heading gets ''."""
    sections: list[tuple[str, list[str]]] = [("", [])]
    for line in body.splitlines():
        heading = _HEADING.match(line)
        if heading:
            sections.append((heading.group(2).strip(), []))
        else:
            sections[-1][1].append(line)
    return [
        (h, "\n".join(lines).strip())
        for h, lines in sections
        if "\n".join(lines).strip()
    ]


def _split_long(text: str, max_chars: int) -> list[str]:
    """Split one over-long paragraph into sentences, then words if needed."""
    pieces: list[str] = []
    for sentence in _SENTENCE_END.split(text):
        while len(sentence) > max_chars:
            cut = sentence.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if sentence:
            pieces.append(sentence)
    return pieces


def _last_sentence(text: str) -> str:
    return _SENTENCE_END.split(text.strip())[-1]


def _pack(units: list[str], max_chars: int) -> list[str]:
    """Pack paragraphs/sentences into chunks of at most max_chars, with a one-sentence overlap."""
    chunks: list[str] = []
    current = ""
    for unit in units:
        candidate = f"{current}\n\n{unit}" if current else unit
        if len(candidate) <= max_chars:
            current = candidate
            continue
        chunks.append(current)
        overlap = _last_sentence(current)
        with_overlap = f"{overlap}\n\n{unit}"
        if len(overlap) <= OVERLAP_MAX_CHARS and len(with_overlap) <= max_chars:
            current = with_overlap
        else:
            current = unit
    if current:
        chunks.append(current)
    return chunks


def chunk_document(doc: Document, max_chars: int = MAX_CHARS) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section, text in _sections(doc.body):
        units: list[str] = []
        for paragraph in re.split(r"\n\s*\n", text):
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            units += (
                [paragraph]
                if len(paragraph) <= max_chars
                else _split_long(paragraph, max_chars)
            )
        header = f"{doc.title} — {section}" if section else doc.title
        for body in _pack(units, max_chars):
            chunks.append(
                Chunk(
                    id=f"{doc.doc_id}#{len(chunks)}",
                    text=f"{header}\n{body}",
                    doc_id=doc.doc_id,
                    title=doc.title,
                    section=section,
                    source=doc.source,
                    is_dummy=doc.is_dummy,
                    category=doc.category,
                )
            )
    return chunks


def chunk_documents(docs: list[Document], max_chars: int = MAX_CHARS) -> list[Chunk]:
    return [chunk for doc in docs for chunk in chunk_document(doc, max_chars)]
