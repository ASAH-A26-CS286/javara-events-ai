"""Knowledge base loading and chunking. Build time only.

Reads the knowledge base as `javara-events-data` writes it (format in
rag/README.md): one Markdown file per document, grouped in `public/` and
`dummy/` folders.

    # Flagship Store Javara Culture Kemang

    > Status: PUBLIC INFORMATION

    ## Informasi

    ### Lokasi dan Alamat Resmi
    ...

    ## Sumber

    * Nama sumber: Flagship Store | Javara Indigenous Indonesia
      * URL: https://javara.co.id/flagship-store/

    ## Catatan
    ...

The `# ` line is the title and the status line sets `is_dummy`. The URLs under
`## Sumber` become the chunk source. `## Sumber` and `## Catatan` describe the
document rather than answer participants, so they are not indexed. Neither are
`README.md` files or the `sources/` folder (the source register).

Chunks follow the headings: a section is split by paragraph only when it is
longer than `max_chars`, and the next chunk then repeats the last sentence of
the previous one. Every chunk text starts with "<title> — <section>" so a chunk
read alone (by the embedder or the LLM) still says what it is about.
"""

import re
from dataclasses import dataclass
from pathlib import Path

MAX_CHARS = 600
OVERLAP_MAX_CHARS = 200

# Status labels -> is_dummy.
STATUSES = {"PUBLIC INFORMATION": False, "DUMMY DATA": True}
# Folders whose name fixes the status of the documents inside.
_FOLDER_IS_DUMMY = {"public": False, "dummy": True}
# Top-level folders that hold KB metadata, not content.
_SKIPPED_FOLDERS = {"sources"}
# `## ` sections that describe the document instead of answering participants.
_NON_CONTENT_SECTIONS = {"sumber", "catatan"}
_SOURCE_SECTION = "sumber"

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_STATUS = re.compile(r"^>\s*Status:\s*(.+?)\s*$", re.IGNORECASE)
_URL = re.compile(r"https?://[^\s)>`]+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class KnowledgeBaseError(ValueError):
    """A knowledge base file is missing required metadata or content."""


@dataclass(frozen=True)
class Document:
    doc_id: str  # file name without extension
    title: str
    source: str
    is_dummy: bool
    category: str  # folder in the KB ("public", "dummy"), or ""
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


def _split_top_sections(
    lines: list[str],
) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """Split at `# `/`## ` headings: (preamble, [(heading, lines)]).

    Deeper headings stay inside their `## ` section.
    """
    preamble: list[str] = []
    sections: list[tuple[str, list[str]]] = []
    for line in lines:
        heading = _HEADING.match(line)
        if heading and len(heading.group(1)) <= 2:
            sections.append((heading.group(2).strip(), [line]))
        elif sections:
            sections[-1][1].append(line)
        else:
            preamble.append(line)
    return preamble, sections


def _read_status(preamble: list[str], name: str) -> tuple[bool, str]:
    """(is_dummy, note) from the `> Status:` blockquote under the title."""
    for i, line in enumerate(preamble):
        match = _STATUS.match(line.strip())
        if not match:
            continue
        label = match.group(1).strip().upper()
        if label not in STATUSES:
            allowed = " or ".join(f"'{s}'" for s in STATUSES)
            raise KnowledgeBaseError(f"{name}: status must be {allowed}, got {label!r}")
        # The rest of the blockquote explains the status (e.g. why it is dummy).
        note: list[str] = []
        for rest in preamble[i + 1 :]:
            if not rest.strip().startswith(">"):
                break
            note.append(rest.strip().lstrip(">").strip())
        return STATUSES[label], " ".join(p for p in note if p)
    raise KnowledgeBaseError(f"{name}: missing '> Status:' line under the title")


def parse_document(path: Path, folder: str = "") -> Document:
    """Parse one KB file. `folder` is its top-level folder in the KB, if any."""
    name = path.name
    lines = path.read_text(encoding="utf-8").splitlines()

    first = next((line for line in lines if line.strip()), "")
    title_match = re.match(r"^#\s+(.+?)\s*$", first)
    if not title_match:
        raise KnowledgeBaseError(f"{name}: first line must be the '# ' title")
    title = title_match.group(1).strip()

    preamble, sections = _split_top_sections(lines[lines.index(first) + 1 :])
    is_dummy, status_note = _read_status(preamble, name)
    expected = _FOLDER_IS_DUMMY.get(folder)
    if expected is not None and expected != is_dummy:
        raise KnowledgeBaseError(
            f"{name}: status does not match the '{folder}/' folder it is in"
        )

    urls: list[str] = []
    content: list[str] = []
    for heading, section_lines in sections:
        key = heading.lower()
        if key == _SOURCE_SECTION:
            for url in _URL.findall("\n".join(section_lines)):
                if url not in urls:
                    urls.append(url)
        if key not in _NON_CONTENT_SECTIONS:
            content += section_lines

    if urls:
        source = " ".join(urls)
    elif is_dummy:
        source = f"DUMMY DATA. {status_note}".strip()
    else:
        raise KnowledgeBaseError(
            f"{name}: public document needs a URL under '## Sumber'"
        )

    body = "\n".join(content).strip()
    if not any(line.strip() and not _HEADING.match(line) for line in content):
        raise KnowledgeBaseError(f"{name}: document has no content")
    return Document(
        doc_id=path.stem,
        title=title,
        source=source,
        is_dummy=is_dummy,
        category=folder,
        body=body,
    )


def load_documents(kb_dir: Path) -> list[Document]:
    docs: list[Document] = []
    for path in sorted(kb_dir.rglob("*.md")):
        parts = path.relative_to(kb_dir).parts
        folder = parts[0] if len(parts) > 1 else ""
        # README files describe the KB; the source register lists where the
        # facts came from. Neither answers participants.
        if path.name.lower() == "readme.md" or folder in _SKIPPED_FOLDERS:
            continue
        docs.append(parse_document(path, folder))
    if not docs:
        raise KnowledgeBaseError(f"no .md documents in {kb_dir}")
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
