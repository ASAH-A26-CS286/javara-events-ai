"""Preprocessing for the sentiment model: `preprocess_text` plus negation marking.

TF-IDF sees words without their order, so "enak" and "tidak enak" share the
feature "enak". Marking the words after a negator ("tidak neg_enak") gives the
negated word its own feature, which lets "tidak enak" and "tidak mengecewakan"
get opposite labels.

Kept apart from `intent_preprocessing` so the intent model and its version do
not change. The same function runs in training, evaluation, and serving.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from app.nlp.intent_preprocessing import PREPROCESSING_VERSION, preprocess_text

SENTIMENT_PREPROCESSING_VERSION = "sentiment-v1.0.0"

NEGATION_PREFIX = "neg_"
# How many words after a negator are marked.
NEGATION_WINDOW = 2

# Spellings of "tidak" that the shared slang map does not cover.
_NEGATOR_VARIANTS = {
    "tdk": "tidak",
    "gag": "tidak",
    "kagak": "tidak",
    "kaga": "tidak",
    "enggak": "tidak",
    "engga": "tidak",
    "ndak": "tidak",
    "tak": "tidak",
}
NEGATORS = frozenset({"tidak", "bukan", "belum", "jangan", "tanpa", "kurang"})
# A clause boundary ends the negation: "tidak panas, nyaman" keeps "nyaman".
_CLAUSE_WORDS = frozenset({"tapi", "tetapi", "namun", "malah", "justru", "dan"})

_CLAUSE_BREAK_RE = re.compile(r"[.,;:!?\n]+")
# "bangettt" -> "banget"; doubled letters are left alone ("saat", "maaf").
_ELONGATED_RE = re.compile(r"([a-z])\1{2,}")


def _mark_negation(clause: str, window: int) -> list[str]:
    marked: list[str] = []
    remaining = 0
    for token in clause.split():
        word = _NEGATOR_VARIANTS.get(token, token)
        if word in NEGATORS:
            marked.append(word)
            remaining = window
        elif word in _CLAUSE_WORDS:
            marked.append(word)
            remaining = 0
        elif remaining > 0:
            marked.append(NEGATION_PREFIX + word)
            remaining -= 1
        else:
            marked.append(word)
    return marked


def preprocess_sentiment_text(text: str, *, window: int = NEGATION_WINDOW) -> str:
    """Normalize a feedback text and mark negated words.

    1. Shorten letters repeated three or more times.
    2. Split into clauses on punctuation, so negation stays inside its clause.
    3. Run `preprocess_text` on each clause (case, slang, punctuation).
    4. Prefix up to `window` words after a negator with `neg_`.
    """
    raw = "" if text is None else str(text)
    shortened = _ELONGATED_RE.sub(r"\1", raw.lower())
    tokens: list[str] = []
    for clause in _CLAUSE_BREAK_RE.split(shortened):
        tokens.extend(_mark_negation(preprocess_text(clause), window))
    return " ".join(tokens)


# A bundle names its preprocessing in metadata.json. Keeping the older entry lets
# SENTIMENT_MODEL_DIR point back at a bundle trained before negation marking.
SENTIMENT_PREPROCESSORS: dict[str, Callable[[str], str]] = {
    PREPROCESSING_VERSION: preprocess_text,
    SENTIMENT_PREPROCESSING_VERSION: preprocess_sentiment_text,
}
