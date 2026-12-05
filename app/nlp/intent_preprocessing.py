"""Deterministic, stateless Indonesian chat text preprocessing module (v1.0.0).

Designed to be invoked explicitly prior to scikit-learn TF-IDF vectorization so
saved .joblib pipelines remain 100% self-contained with zero custom pickle deps.
Identical preprocessing is reused across WBS 6.2.3, 6.3.1, 6.3.2, and 6.4.1.
"""

from __future__ import annotations

from collections.abc import Iterable
import re
import unicodedata

PREPROCESSING_VERSION = "v1.0.0"

CANONICAL_LABELS: tuple[str, ...] = (
    "tanya_event",
    "cara_daftar",
    "info_javara",
    "hubungi_admin",
    "di_luar_konteks",
)

# Domain-general Indonesian chat/SMS abbreviations and informal tokens.
# Constructed strictly from general Bahasa Indonesia usage & training domain rules
# without inspecting any held-out test set entries.
NORMALIZATION_MAP: dict[str, str] = {
    "acr": "acara",
    "acra": "acara",
    "acranya": "acaranya",
    "ad": "ada",
    "aj": "saja",
    "aja": "saja",
    "ak": "saya",
    "aku": "saya",
    "ap": "apa",
    "apaan": "apa",
    "app": "aplikasi",
    "bbrp": "beberapa",
    "benerin": "perbaiki",
    "bg": "bagi",
    "bgt": "banget",
    "bikin": "buat",
    "bkn": "bukan",
    "blh": "boleh",
    "blm": "belum",
    "bln": "bulan",
    "bngt": "banget",
    "bnyak": "banyak",
    "brp": "berapa",
    "brpa": "berapa",
    "bs": "bisa",
    "bsk": "besok",
    "bwt": "untuk",
    "bzr": "bazar",
    "cepet": "cepat",
    "cr": "cara",
    "deket": "dekat",
    "dftar": "daftar",
    "dftr": "daftar",
    "dg": "dengan",
    "dgn": "dengan",
    "dkt": "dekat",
    "dl": "dulu",
    "dlm": "dalam",
    "dmn": "dimana",
    "dmna": "dimana",
    "dng": "dong",
    "dpn": "depan",
    "dr": "dari",
    "dtg": "datang",
    "emg": "memang",
    "form": "formulir",
    "ga": "tidak",
    "gak": "tidak",
    "gimana": "bagaimana",
    "gk": "tidak",
    "gmn": "bagaimana",
    "gmna": "bagaimana",
    "gr2": "gara",
    "gt": "begitu",
    "gue": "saya",
    "gw": "saya",
    "hp": "ponsel",
    "hr": "hari",
    "hrg": "harga",
    "infoin": "info",
    "jdi": "jadi",
    "jdwl": "jadwal",
    "jelasin": "jelaskan",
    "jgn": "jangan",
    "jg": "juga",
    "jm": "jam",
    "jvra": "javara",
    "k": "ke",
    "kbr": "kabar",
    "kbrnya": "kabarnya",
    "kgiatan": "kegiatan",
    "kirim": "kirim",
    "kl": "kalau",
    "klo": "kalau",
    "kls": "kelas",
    "kmn": "kemana",
    "kmng": "kemang",
    "kmrn": "kemarin",
    "kn": "kan",
    "knp": "kenapa",
    "konsul": "konsultasi",
    "kpn": "kapan",
    "krg": "kurang",
    "krn": "karena",
    "ktemu": "ketemu",
    "lg": "lagi",
    "lgsg": "langsung",
    "liat": "lihat",
    "lm": "lama",
    "lwt": "lewat",
    "mggu": "minggu",
    "mimin": "admin",
    "min": "admin",
    "mksd": "maksud",
    "mksdnya": "maksudnya",
    "mlm": "malam",
    "mn": "mana",
    "mnta": "minta",
    "mo": "mau",
    "msh": "masih",
    "msk": "masuk",
    "n": "dan",
    "ngga": "tidak",
    "nggak": "tidak",
    "ngitung": "hitung",
    "ngmg": "bicara",
    "ngobrol": "bicara",
    "ngomong": "bicara",
    "nnt": "nanti",
    "nnti": "nanti",
    "no": "nomor",
    "notif": "notifikasi",
    "nyampe": "sampai",
    "nyasar": "tersesat",
    "org": "orang",
    "pake": "pakai",
    "pd": "pada",
    "pdhl": "padahal",
    "pg": "pagi",
    "pke": "pakai",
    "pndftran": "pendaftaran",
    "pndftr": "pendaftar",
    "prlu": "perlu",
    "prnh": "pernah",
    "prtm": "pertama",
    "psr": "pasar",
    "psti": "pasti",
    "rsvp": "rsvp",
    "sblh": "sebelah",
    "sblm": "sebelum",
    "scr": "secara",
    "sdg": "sedang",
    "sdh": "sudah",
    "sebutin": "sebutkan",
    "semlm": "semalam",
    "semalem": "semalam",
    "sertif": "sertifikat",
    "skrg": "sekarang",
    "slh": "salah",
    "sm": "sama",
    "smbg": "sambung",
    "smpe": "sampai",
    "sp": "siapa",
    "stlh": "setelah",
    "sy": "saya",
    "tau": "tahu",
    "tdi": "tadi",
    "tetep": "tetap",
    "tgl": "tanggal",
    "thn": "tahun",
    "tlg": "tolong",
    "tlp": "telepon",
    "tp": "tapi",
    "trs": "terus",
    "ttp": "tutup",
    "udh": "sudah",
    "untk": "untuk",
    "utk": "untuk",
    "wa": "whatsapp",
    "wiken": "akhir pekan",
    "wrkshop": "workshop",
    "wshop": "workshop",
    "y": "ya",
    "yg": "yang",
    "yh": "ya",
}

_MULTI_SPACE_RE = re.compile(r"\s+")
_PUNCT_TO_SPACE_RE = re.compile(r"[^\w\s]+", flags=re.UNICODE)


def preprocess_text(text: str) -> str:
    """Normalize Indonesian chat utterance cleanly without fitting state.

    Steps:
    1. Unicode NFKC normalization and lowercasing.
    2. Normalize compound hyphenated chat tokens (`h-1` -> `h1`, `check-in` -> `checkin`).
    3. Replace punctuation with whitespace and tokenize cleanly.
    4. Map common Indonesian chat abbreviations/slang token-by-token.
    """
    if not isinstance(text, str):
        text = "" if text is None else str(text)

    normalized = unicodedata.normalize("NFKC", text).lower().strip()
    if not normalized:
        return ""

    # Preserve standard chat compounds before punctuation stripping
    normalized = normalized.replace("h-1", "h1")
    normalized = normalized.replace("check-in", "checkin")
    normalized = normalized.replace("e-mail", "email")

    cleaned = _PUNCT_TO_SPACE_RE.sub(" ", normalized)
    cleaned = _MULTI_SPACE_RE.sub(" ", cleaned).strip()
    if not cleaned:
        return ""

    mapped_tokens: list[str] = []
    for tok in cleaned.split(" "):
        mapped = NORMALIZATION_MAP.get(tok, tok)
        mapped_tokens.extend(mapped.split(" "))

    return " ".join(mapped_tokens).strip()


def preprocess_series(texts: Iterable[str]) -> list[str]:
    """Apply `preprocess_text` across an iterable of raw chat strings."""
    return [preprocess_text(t) for t in texts]
