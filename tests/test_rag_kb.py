"""Knowledge base loading and chunking (rag/kb.py)."""

import itertools
from pathlib import Path

import pytest

from rag.kb import (
    Document,
    KnowledgeBaseError,
    chunk_document,
    chunk_documents,
    load_documents,
    parse_document,
)

FIXTURE_KB = Path(__file__).parent / "fixtures" / "kb"


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _doc(body: str, title: str = "Dok") -> Document:
    return Document(
        doc_id="dok", title=title, source="uji", is_dummy=True, category="", body=body
    )


# ---------------------------------------------------------------- loading


def test_fixture_kb_loads_with_sources_and_dummy_labels():
    docs = load_documents(FIXTURE_KB)
    assert {d.doc_id for d in docs} == {
        "profil-javara",
        "javara-store-kemang",
        "faq-event",
    }
    assert all(d.source and d.is_dummy for d in docs)


@pytest.mark.parametrize(
    ("front_matter", "error"),
    [
        ("title: A\nis_dummy: false", "source"),
        ("source: x\nis_dummy: false", "title"),
        ("title: A\nsource: x", "is_dummy"),
        ("title: A\nsource: x\nis_dummy: 'ya'", "is_dummy"),
    ],
)
def test_parse_rejects_missing_metadata(tmp_path, front_matter, error):
    path = _write(tmp_path, "a.md", f"---\n{front_matter}\n---\nIsi.\n")
    with pytest.raises(KnowledgeBaseError, match=error):
        parse_document(path)


def test_parse_rejects_missing_front_matter_and_empty_body(tmp_path):
    with pytest.raises(KnowledgeBaseError, match="front matter"):
        parse_document(_write(tmp_path, "a.md", "## Judul\nIsi."))
    with pytest.raises(KnowledgeBaseError, match="no content"):
        parse_document(
            _write(
                tmp_path, "b.md", "---\ntitle: A\nsource: x\nis_dummy: true\n---\n\n"
            )
        )


def test_load_skips_readme_and_requires_documents(tmp_path):
    _write(tmp_path, "README.md", "Format knowledge base.")
    with pytest.raises(KnowledgeBaseError, match="no .md documents"):
        load_documents(tmp_path)


# --------------------------------------------------------------- chunking


def test_chunks_follow_headings_and_carry_title():
    chunks = chunk_document(
        _doc("Pembuka.\n\n## Jam buka\nBuka 09.00.\n\n## Parkir\nAda.")
    )
    assert [c.section for c in chunks] == ["", "Jam buka", "Parkir"]
    assert chunks[0].text == "Dok\nPembuka."
    assert chunks[1].text == "Dok — Jam buka\nBuka 09.00."
    assert [c.id for c in chunks] == ["dok#0", "dok#1", "dok#2"]


def test_fixture_chunk_ids_are_unique_and_metadata_is_kept():
    chunks = chunk_documents(load_documents(FIXTURE_KB))
    assert len({c.id for c in chunks}) == len(chunks)
    kemang = [c for c in chunks if c.doc_id == "javara-store-kemang"]
    assert {c.section for c in kemang} == {"Alamat", "Jam buka", "Parkir"}
    assert all(c.metadata()["is_dummy"] is True for c in chunks)


def test_long_section_is_split_with_one_sentence_overlap():
    paragraphs = [
        f"Paragraf {i} kalimat pertama. Kalimat penutup {i}." for i in range(8)
    ]
    chunks = chunk_document(
        _doc("## Bagian\n" + "\n\n".join(paragraphs)), max_chars=120
    )
    assert len(chunks) > 1
    for previous, current in itertools.pairwise(chunks):
        last_sentence = previous.text.splitlines()[-1].split(". ")[-1]
        assert current.text.split("\n", 1)[1].startswith(last_sentence)
    body = "\n".join(c.text for c in chunks)
    assert all(p.split(". ")[0] in body for p in paragraphs)  # nothing dropped


def test_very_long_sentence_is_split_by_words():
    sentence = " ".join(["kata"] * 200)
    chunks = chunk_document(_doc(sentence), max_chars=100)
    assert len(chunks) > 1
    assert all(len(c.text.split("\n", 1)[1]) <= 100 for c in chunks)
