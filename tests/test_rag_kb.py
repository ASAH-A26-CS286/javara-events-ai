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

PUBLIC_DOC = """# Flagship Store Kemang

> Status: PUBLIC INFORMATION

## Informasi

### Alamat

Jl. Kemang Utara A No. 3.

## Sumber

* Nama sumber: Flagship Store
  * URL: https://javara.co.id/flagship-store/
  * Tanggal akses: 2026-12-05
* Nama sumber: Contact Us
  * URL: https://javara.co.id/contact-us/

## Catatan

* Jam buka belum dapat diverifikasi.
"""


def test_fixture_kb_loads_with_sources_and_dummy_labels():
    docs = load_documents(FIXTURE_KB)
    assert {d.doc_id for d in docs} == {
        "profil-javara",
        "javara-store-kemang",
        "faq-event",
    }
    assert all(d.source.startswith("DUMMY DATA. Sampel uji") for d in docs)
    assert all(d.is_dummy and d.category == "dummy" for d in docs)


def test_parse_reads_title_status_and_source_urls(tmp_path):
    doc = parse_document(_write(tmp_path, "kemang.md", PUBLIC_DOC), "public")
    assert doc.title == "Flagship Store Kemang"
    assert doc.is_dummy is False
    assert doc.category == "public"
    assert doc.source == (
        "https://javara.co.id/flagship-store/ https://javara.co.id/contact-us/"
    )


def test_sumber_and_catatan_are_not_indexed(tmp_path):
    doc = parse_document(_write(tmp_path, "kemang.md", PUBLIC_DOC))
    chunks = chunk_document(doc)
    assert [c.section for c in chunks] == ["Alamat"]
    assert "Status" not in doc.body
    assert "javara.co.id" not in doc.body
    assert "Jam buka" not in doc.body


def test_dummy_without_sumber_takes_its_source_from_the_status_note(tmp_path):
    text = (
        "# FAQ\n\n> Status: DUMMY DATA\n>\n> Simulasi\n> untuk uji.\n\n## FAQ\n\nIsi.\n"
    )
    doc = parse_document(_write(tmp_path, "faq.md", text))
    assert doc.is_dummy is True
    assert doc.source == "DUMMY DATA. Simulasi untuk uji."


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ("## Informasi\nIsi.", "title"),
        ("# A\n\n## Informasi\nIsi.", "Status"),
        ("# A\n\n> Status: RAHASIA\n\n## Informasi\nIsi.", "status must be"),
        ("# A\n\n> Status: PUBLIC INFORMATION\n\n## Informasi\nIsi.", "Sumber"),
        (
            "# A\n\n> Status: DUMMY DATA\n\n## Informasi\n\n### Kosong\n",
            "no content",
        ),
    ],
)
def test_parse_rejects_missing_metadata_or_content(tmp_path, text, error):
    with pytest.raises(KnowledgeBaseError, match=error):
        parse_document(_write(tmp_path, "a.md", text))


def test_status_must_match_its_folder(tmp_path):
    with pytest.raises(KnowledgeBaseError, match="'dummy/' folder"):
        parse_document(_write(tmp_path, "a.md", PUBLIC_DOC), "dummy")


def test_load_skips_readme_and_source_register(tmp_path):
    (tmp_path / "public").mkdir()
    (tmp_path / "sources").mkdir()
    _write(tmp_path, "README.md", "Format knowledge base.")
    _write(tmp_path, "sources/source-register.md", "# Register\n\nDaftar sumber.")
    _write(tmp_path, "public/kemang.md", PUBLIC_DOC)
    assert [d.doc_id for d in load_documents(tmp_path)] == ["kemang"]


def test_load_requires_documents(tmp_path):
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
