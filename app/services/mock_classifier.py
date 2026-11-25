"""Keyword-based MOCK classifiers for local development and BE integration.

These stand in for the trained models until the real ones land:
- intent model: /predict-intent uses the trained model <= 7 Dec 2026 (6.4.1)
- sentiment model: /predict-sentiment uses the trained model <= 8 Dec 2026

Do NOT treat mock confidence as a model metric. The final confidence
threshold is set from the evaluated model (6.3.3, 5-6 Dec 2026).
"""

from app.schemas.intent import Intent
from app.schemas.sentiment import Sentiment

# Initial threshold for the "clarify" path (API contract §2.2).
CONFIDENCE_THRESHOLD = 0.60
# model_used for every mock response (API contract §2.0f).
MOCK_MODEL_USED = "mock"
_MATCH_CONFIDENCE = 0.85
_NO_MATCH_CONFIDENCE = 0.55

# Checked in order: first intent with a matching keyword wins. Keep
# hubungi_admin and cara_daftar before tanya_event so "cara daftar event
# masak" routes to cara_daftar, not tanya_event.
_INTENT_KEYWORDS: dict[Intent, tuple[str, ...]] = {
    Intent.HUBUNGI_ADMIN: (
        "admin",
        "petugas",
        "orangnya",
        "manusia",
        "komplain",
        "keluhan",
        "hubungkan",
        "bicara dengan",
        "ngomong sama",
        "customer service",
    ),
    Intent.CARA_DAFTAR: (
        "daftar",
        "registrasi",
        "pendaftaran",
        "cara ikut",
        "ikut acara",
        "gabung",
        "syarat",
        "biaya",
        "berbayar",
        "gratis",
    ),
    Intent.TANYA_EVENT: (
        "event",
        "acara",
        "kapan",
        "jadwal",
        "tanggal",
        "jam berapa",
        "lokasi",
        "tempat",
        "di mana",
        "dimana",
        "tema",
        "chef",
        "kolaborator",
        "kuota",
        "workshop",
        "kelas",
    ),
    Intent.INFO_JAVARA: (
        "javara",
        "toko",
        "store",
        "kemang",
        "produk",
        "jual",
        "jam buka",
        "alamat",
        "organik",
        "artisan",
        "cabang",
    ),
    Intent.DI_LUAR_KONTEKS: (
        "presiden",
        "cuaca",
        "politik",
        "lelucon",
        "lawak",
        "bola",
        "sepak bola",
        "bitcoin",
        "crypto",
        "lagu",
        "film",
    ),
}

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


def _scores(top: Intent, confidence: float) -> dict[str, float]:
    """Mock score distribution: the top intent keeps its confidence, the
    remaining mass is split evenly. Values sum to 1.0 (rounding-safe)."""
    others = round((1.0 - confidence) / (len(Intent) - 1), 4)
    scores = {intent.value: others for intent in Intent}
    scores[top.value] = round(1.0 - others * (len(Intent) - 1), 4)
    return scores


def predict_intent_mock(text: str) -> tuple[Intent, float, dict[str, float]]:
    """Classify by keyword. No match -> di_luar_konteks, low confidence."""
    lowered = text.lower()
    for intent, keywords in _INTENT_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return intent, _MATCH_CONFIDENCE, _scores(intent, _MATCH_CONFIDENCE)
    return (
        Intent.DI_LUAR_KONTEKS,
        _NO_MATCH_CONFIDENCE,
        _scores(Intent.DI_LUAR_KONTEKS, _NO_MATCH_CONFIDENCE),
    )


def predict_sentiment_mock(text: str) -> tuple[Sentiment, float]:
    """Classify by keyword. Negative wins on mixed feedback."""
    lowered = text.lower()
    if any(keyword in lowered for keyword in _NEGATIVE_KEYWORDS):
        return Sentiment.NEGATIF, _MATCH_CONFIDENCE
    if any(keyword in lowered for keyword in _POSITIVE_KEYWORDS):
        return Sentiment.POSITIF, _MATCH_CONFIDENCE
    return Sentiment.POSITIF, _NO_MATCH_CONFIDENCE
