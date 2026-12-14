"""Keyword-based MOCK sentiment classifier for local development and BE integration.

It stands in for the trained sentiment model until that lands. Intent already
uses the trained model (app/ml/intent_classifier.py).

Do NOT treat mock confidence as a model metric.
"""

from app.schemas.sentiment import Sentiment

# model_used for every mock response.
MOCK_MODEL_USED = "mock"
_MATCH_CONFIDENCE = 0.85
_NO_MATCH_CONFIDENCE = 0.55

_POSITIVE_KEYWORDS = (
    "bagus",
    "seru",
    "senang",
    "suka",
    "mantap",
    "puas",
    "keren",
    "enak",
    "luar biasa",
    "menyenangkan",
    "ramai",
    "rekomendasi",
    "recommended",
    "asik",
    "asyik",
)

# Phrases, not bare words: "lama" alone would also match "selama".
_NEGATIVE_KEYWORDS = (
    "kecewa",
    "buruk",
    "jelek",
    "mahal",
    "sepi",
    "bosan",
    "membosankan",
    "tidak puas",
    "tidak bagus",
    "tidak enak",
    "tidak seru",
    "kurang seru",
    "kurang bagus",
    "kurang puas",
    "mengecewakan",
    "parah",
    "berantakan",
    "lama banget",
    "menunggu lama",
)


def predict_sentiment_mock(text: str) -> tuple[Sentiment, float]:
    """Classify by keyword. Negative wins on mixed feedback."""
    lowered = text.lower()
    if any(keyword in lowered for keyword in _NEGATIVE_KEYWORDS):
        return Sentiment.NEGATIVE, _MATCH_CONFIDENCE
    if any(keyword in lowered for keyword in _POSITIVE_KEYWORDS):
        return Sentiment.POSITIVE, _MATCH_CONFIDENCE
    return Sentiment.POSITIVE, _NO_MATCH_CONFIDENCE
