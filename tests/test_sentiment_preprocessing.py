"""Negation marking applied to feedback before the sentiment model."""

import pytest

from app.nlp import preprocess_sentiment_text, preprocess_text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Makanannya enak", "makanannya enak"),
        ("Makanannya tidak enak", "makanannya tidak neg_enak"),
        # Informal and misspelled negators end up as "tidak".
        ("gak enak", "tidak neg_enak"),
        ("tdk enak", "tidak neg_enak"),
        ("enggak enak", "tidak neg_enak"),
        # At most two words are marked.
        ("tidak satu dua tiga empat", "tidak neg_satu neg_dua tiga empat"),
        # Punctuation and conjunctions end the negation.
        ("tidak panas, nyaman", "tidak neg_panas nyaman"),
        ("tidak panas tapi nyaman", "tidak neg_panas tapi nyaman"),
        # A second negator starts its own span.
        ("tidak panas dan tidak sempit", "tidak neg_panas dan tidak neg_sempit"),
        ("enaaak bangettt", "enak banget"),
    ],
)
def test_marks_negated_words(text: str, expected: str) -> None:
    assert preprocess_sentiment_text(text) == expected


@pytest.mark.parametrize("text", ["", "   ", "!!!", None])
def test_blank_input_gives_empty_text(text) -> None:
    assert preprocess_sentiment_text(text) == ""


def test_shared_preprocessing_is_unchanged() -> None:
    # The intent model was trained on this form; negation marks must not leak in.
    assert preprocess_text("gak enak") == "tidak enak"
