"""Scoring sheet for the promotional drafts.

Two steps:

    AI_INTERNAL_API_KEY=... uv run python -m eval.promo_sheet generate
    uv run python -m eval.promo_sheet summarize

`generate` sends the 10 test events in eval/promo_events.json to the live
/generate-caption and /generate-image (the same calls the back-end makes),
saves the caption and both posters under eval/promo_output/<event id>/, and
writes the scoring sheet eval/penilaian-event-uji.md. Posters are stored as
JPEG (quality 90) to keep the repo small; the service itself returns PNG.

The reviewers then fill in the score tables in the sheet. `summarize` reads
those tables, computes the averages per criterion against the pass
threshold, and writes them into the recap section of the same sheet.
"""

import argparse
import base64
import io
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
from PIL import Image

from app.core.dates import format_date_id, format_time_id
from app.schemas.generate import PromoEvent
from app.services.image import choose_archetype

HERE = Path(__file__).parent
EVENTS_FILE = HERE / "promo_events.json"
OUTPUT_DIR = HERE / "promo_output"
SHEET_FILE = HERE / "penilaian-event-uji.md"

DEFAULT_AI_URL = "https://javara-events-ai-ks6ykc5vqa-et.a.run.app"
WEB_BASE_URL = "https://asah-a26-cs286.web.app"

REVIEWERS = ("Naufal Falah Abdurrazaq", "Aminadab Yunus")
CRITERIA = ("Ketepatan", "Kelengkapan", "Keterbacaan", "Layout & rasio")
PASS_AVERAGE = 4.0
# No single accuracy score may fall below this.
PASS_MIN_ACCURACY = 4

RATIOS = {"4:5": "4x5", "9:16": "9x16"}
JPEG_QUALITY = 90

RECAP_START = "<!-- REKAP:START -->"
RECAP_END = "<!-- REKAP:END -->"

PROMO_FIELDS = (
    "id",
    "title",
    "theme",
    "scheduled_at",
    "location_type",
    "location_name",
    "collaborator",
)


def _load_events() -> list[dict]:
    events = json.loads(EVENTS_FILE.read_text(encoding="utf-8"))
    for event in events:
        event["registration_url"] = f"{WEB_BASE_URL}/events/{event['id']}"
    return events


def _post(client: httpx.Client, path: str, payload: dict, timeout: float) -> dict:
    response = client.post(path, json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def _save_poster(result: dict, path: Path) -> int:
    """Store one poster as JPEG; return the size of the PNG the service sent."""
    png = base64.b64decode(result["image_base64"])
    with Image.open(io.BytesIO(png)) as image:
        image.convert("RGB").save(path, "JPEG", quality=JPEG_QUALITY, optimize=True)
    return len(png)


def _generate_one(client: httpx.Client, event: dict) -> dict:
    out = OUTPUT_DIR / event["id"]
    out.mkdir(parents=True, exist_ok=True)
    meta: dict = {"event_id": event["id"]}

    started = time.monotonic()
    caption = _post(
        client, "/generate-caption", {"event": event, "is_regenerate": False}, 40
    )
    (out / "caption.txt").write_text(caption["caption"] + "\n", encoding="utf-8")
    meta["caption"] = {
        "model_used": caption["model_used"],
        "fallback_used": caption["fallback_used"],
        "latency_ms": caption["latency_ms"],
    }

    promo_event = {k: event[k] for k in PROMO_FIELDS}
    # The response does not carry the layout; the service picks it from the
    # title and theme with this same function.
    meta["archetype"] = choose_archetype(PromoEvent.model_validate(promo_event))
    image = _post(
        client,
        "/generate-image",
        {"event": promo_event, "ratios": list(RATIOS), "is_regenerate": False},
        90,
    )
    meta["images"] = {}
    for result in image["images"]:
        key = RATIOS[result["ratio"]]
        info = {
            "status": result["status"],
            "model_used": result["model_used"],
            "fallback_used": result["fallback_used"],
        }
        if result["status"] == "success":
            info["width"], info["height"] = result["width"], result["height"]
            info["png_bytes"] = _save_poster(result, out / f"poster_{key}.jpg")
        else:
            info["error"] = result["error"]["message"]
        meta["images"][key] = info
    meta["elapsed_s"] = round(time.monotonic() - started, 1)

    (out / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return meta


def _fact_checks(event: dict, caption: str) -> list[tuple[str, bool]]:
    when = datetime.fromisoformat(event["scheduled_at"])
    facts = {
        "judul": event["title"],
        "tanggal": format_date_id(when),
        "jam": format_time_id(when),
        "lokasi": event["location_name"],
        "kolaborator": event["collaborator"],
        "tautan daftar": event["registration_url"],
    }
    text = caption.casefold()
    # An optional field left empty (e.g. no collaborator) has nothing to check.
    return [(name, value.casefold() in text) for name, value in facts.items() if value]


def _poster_cell(event_id: str, key: str, width: int, info: dict) -> str:
    if info["status"] != "success":
        return f"Gagal: {info.get('error', '-')}"
    src = f"promo_output/{event_id}/poster_{key}.jpg"
    return f'<a href="{src}"><img src="{src}" width="{width}"></a>'


def _model_line(meta: dict) -> str:
    parts = [
        f"caption `{meta['caption']['model_used']}`"
        + (" (fallback)" if meta["caption"]["fallback_used"] else "")
    ]
    for key, label in (("4x5", "4:5"), ("9x16", "9:16")):
        info = meta["images"][key]
        model = info["model_used"] or "-"
        flag = " (fallback)" if info["fallback_used"] else ""
        parts.append(f"{label} `{model}`{flag}")
    return " · ".join(parts)


def _score_table() -> list[str]:
    head = "| Penilai | " + " | ".join(CRITERIA) + " | Catatan |"
    rows = [head, "|" + "---|" * (len(CRITERIA) + 2)]
    rows += [f"| {name} |" + "  |" * (len(CRITERIA) + 1) for name in REVIEWERS]
    return rows


SHEET_INTRO = """# Penilaian Draft Promosi: 10 Event Uji

Lembar evaluasi kualitas draft promosi (rencana pengujian "Evaluasi kualitas draft"). Caption dan poster di bawah adalah **hasil asli generator** (Gemini + penempelan teks Pillow), bukan template: dibuat {generated_at} WIB oleh `uv run python -m eval.promo_sheet generate`, lewat `/generate-caption` dan `/generate-image` di `{ai_url}` (revisi `{revision}`). Data 10 event bersifat sintetis ([`promo_events.json`](promo_events.json)) dan dipilih agar mencakup kelima kode tema kontrak data (`shop`, `eat`, `learn`, `artisan_collab`, `workshop_tasting`) ditambah tema teks bebas, keempat layout poster, serta lokasi Javara Store Kemang maupun lokasi mitra.

Poster disimpan sebagai JPEG kualitas 90 agar repo tetap ringan; service mengirim PNG dengan ukuran sama. Klik gambar untuk melihat ukuran penuh.

**Penilai:** {reviewers}. Setiap penilai mengisi barisnya sendiri tanpa melihat skor penilai lain.

## Rubrik (skala 1–5)

Satu skor per kriteria untuk setiap event, mencakup caption dan kedua poster. Jika kualitas poster 4:5 dan 9:16 berbeda, pakai skor yang **lebih rendah**.

| Kriteria | Yang dinilai | 5 | 3 | 1 |
|---|---|---|---|---|
| **Ketepatan** | Judul, tanggal, jam WIB, lokasi, dan kolaborator di caption dan poster sama dengan data event. Tidak ada informasi karangan (harga, fasilitas, kuota, nama lain). | Semua tepat, tidak ada karangan | Ada kekeliruan kecil yang tidak menyesatkan (mis. penulisan nama) | Tanggal, jam, atau lokasi salah, atau ada informasi karangan |
| **Kelengkapan** | Caption: ajakan, deskripsi singkat, tanggal & jam, lokasi, tautan daftar, hashtag. Poster: judul, tanggal & jam, lokasi. | Semua unsur ada | Kurang 1–2 unsur pendukung | Unsur inti (judul, tanggal, lokasi, tautan) hilang |
| **Keterbacaan** | Teks poster terbaca jelas di layar HP: kontras, ukuran huruf, tidak tertutup objek. Caption mudah dibaca dan bahasanya wajar. | Semua teks langsung terbaca | Sebagian teks perlu diperhatikan untuk terbaca | Teks utama sulit atau tidak terbaca |
| **Layout & rasio** | 4:5 = 1080×1350, 9:16 = 1080×1920. Teks di area aman, tidak terpotong, komposisi rapi; background sesuai tema dan tanpa artefak (teks palsu, watermark, kotak/mockup). | Rapi di kedua rasio, siap unggah | Layak unggah dengan sedikit penyesuaian | Teks terpotong, rasio salah, atau background tidak layak |

**Ambang lulus:** rata-rata setiap kriteria **≥ {pass_avg:.1f}**, dan **tidak ada skor Ketepatan di bawah {pass_min}**.

## Rekap

{recap_start}
_Belum ada skor. Setelah kedua penilai selesai mengisi, jalankan `uv run python -m eval.promo_sheet summarize`._
{recap_end}
"""


def _write_sheet(events: list[dict], metas: dict[str, dict], revision: str) -> None:
    lines = [
        SHEET_INTRO.format(
            generated_at=datetime.now().strftime("%d-%m-%Y %H.%M"),
            ai_url=os.environ.get("AI_URL", DEFAULT_AI_URL),
            revision=revision,
            reviewers=" dan ".join(REVIEWERS),
            pass_avg=PASS_AVERAGE,
            pass_min=PASS_MIN_ACCURACY,
            recap_start=RECAP_START,
            recap_end=RECAP_END,
        )
    ]
    for n, event in enumerate(events, 1):
        meta = metas[event["id"]]
        when = datetime.fromisoformat(event["scheduled_at"])
        caption = (OUTPUT_DIR / event["id"] / "caption.txt").read_text(encoding="utf-8")
        checks = _fact_checks(event, caption)
        lines += [
            f"## Event {n}: {event['title']}",
            "",
            "**Data event (acuan ketepatan):**",
            "",
            f"- Tema: {event['theme']}",
            f"- Waktu: {format_date_id(when)}, {format_time_id(when)} WIB",
            f"- Lokasi: {event['location_name']}",
            f"- Kolaborator: {event['collaborator'] or '-'}",
            f"- Kuota: {event['target_participants']} peserta",
            f"- Deskripsi admin: {event['description']}",
            f"- Tautan daftar: {event['registration_url']}",
            f"- Layout poster: `{meta.get('archetype', '-')}`",
            "",
            f"**Model:** {_model_line(meta)}",
            "",
            "**Caption:**",
            "",
            *[f"> {line}" if line else ">" for line in caption.rstrip().split("\n")],
            "",
            "Cek otomatis caption: "
            + " · ".join(f"{name} {'✅' if ok else '❌'}" for name, ok in checks),
            "",
            "**Poster:**",
            "",
            "| Feed 4:5 | Story 9:16 |",
            "|---|---|",
            "| "
            + _poster_cell(event["id"], "4x5", 320, meta["images"]["4x5"])
            + " | "
            + _poster_cell(event["id"], "9x16", 225, meta["images"]["9x16"])
            + " |",
            "",
            "**Skor:**",
            "",
            *_score_table(),
            "",
        ]
    SHEET_FILE.write_text("\n".join(lines), encoding="utf-8")


def _sheet_has_scores() -> bool:
    if not SHEET_FILE.exists():
        return False
    return bool(_read_scores(SHEET_FILE.read_text(encoding="utf-8")))


def generate(args: argparse.Namespace) -> None:
    key = os.environ.get("AI_INTERNAL_API_KEY")
    if not key:
        sys.exit("Set AI_INTERNAL_API_KEY (Secret Manager: internal-api-key).")
    if _sheet_has_scores() and not args.force:
        sys.exit(f"{SHEET_FILE.name} already has scores; use --force to overwrite.")

    events = _load_events()
    if args.only:
        events = [e for e in events if e["id"] in args.only]
    base_url = os.environ.get("AI_URL", DEFAULT_AI_URL)
    with httpx.Client(base_url=base_url, headers={"X-API-Key": key}) as client:
        health = client.get("/health", timeout=60).json()
        print(f"health: {health.get('status')} {health.get('version', '')}".strip())
        revision = args.revision or health.get("revision") or "-"
        for event in events:
            meta = _generate_one(client, event)
            print(f"{event['id']}: {_model_line(meta)} ({meta['elapsed_s']} s)")

    all_events = _load_events()
    metas = {}
    for event in all_events:
        path = OUTPUT_DIR / event["id"] / "meta.json"
        if not path.exists():
            sys.exit(f"Missing output for {event['id']}; run generate without --only.")
        metas[event["id"]] = json.loads(path.read_text(encoding="utf-8"))
    _write_sheet(all_events, metas, revision)
    print(f"Sheet written: {SHEET_FILE}")


# ---------------------------------------------------------------- summarize

_SCORE_ROW = re.compile(r"^\|\s*(?P<name>[^|]+?)\s*\|(?P<cells>.*)\|\s*$")


def _read_scores(text: str) -> dict[str, dict[str, list[int]]]:
    """{event heading: {reviewer: [score per criterion]}} for filled rows."""
    scores: dict[str, dict[str, list[int]]] = {}
    event = None
    for line in text.splitlines():
        if line.startswith("## Event "):
            event = line[3:].strip()
            continue
        match = _SCORE_ROW.match(line)
        if not event or not match or match["name"] not in REVIEWERS:
            continue
        cells = [c.strip() for c in match["cells"].split("|")][: len(CRITERIA)]
        if not all(cells):
            continue
        values = [int(c) for c in cells]
        if any(not 1 <= v <= 5 for v in values):
            sys.exit(f"Score outside 1-5 in '{event}' for {match['name']}.")
        scores.setdefault(event, {})[match["name"]] = values
    return scores


def _recap(scores: dict[str, dict[str, list[int]]]) -> str:
    events_total = len(_load_events())
    filled = sum(len(by_reviewer) for by_reviewer in scores.values())
    columns = list(zip(*(v for r in scores.values() for v in r.values()), strict=True))
    averages = [sum(col) / len(col) for col in columns]
    min_accuracy = min(columns[0])
    passed = all(a >= PASS_AVERAGE for a in averages) and (
        min_accuracy >= PASS_MIN_ACCURACY
    )

    out = [
        f"Skor terisi: {filled} dari {events_total * len(REVIEWERS)} baris "
        f"({events_total} event × {len(REVIEWERS)} penilai).",
        "",
        "| Kriteria | Rata-rata | Ambang | Hasil |",
        "|---|---|---|---|",
    ]
    for name, avg in zip(CRITERIA, averages, strict=True):
        ok = avg >= PASS_AVERAGE
        out.append(
            f"| {name} | {avg:.2f} | ≥ {PASS_AVERAGE:.1f} | {'Lulus' if ok else 'Belum'} |"
        )
    out.append(
        f"| Ketepatan terendah | {min_accuracy} | ≥ {PASS_MIN_ACCURACY} | "
        f"{'Lulus' if min_accuracy >= PASS_MIN_ACCURACY else 'Belum'} |"
    )

    out += ["", "| Penilai | " + " | ".join(CRITERIA) + " |", "|" + "---|" * 5]
    for reviewer in REVIEWERS:
        rows = [r[reviewer] for r in scores.values() if reviewer in r]
        if rows:
            avgs = [sum(c) / len(c) for c in zip(*rows, strict=True)]
            out.append(f"| {reviewer} | " + " | ".join(f"{a:.2f}" for a in avgs) + " |")

    gaps = [
        (event, CRITERIA[i])
        for event, by_reviewer in scores.items()
        if len(by_reviewer) == len(REVIEWERS)
        for i, pair in enumerate(zip(*by_reviewer.values(), strict=True))
        if max(pair) - min(pair) > 1
    ]
    out += [
        "",
        f"Selisih skor antarpenilai lebih dari 1 poin: {len(gaps)} kasus"
        + (": " + "; ".join(f"{e} ({c})" for e, c in gaps) if gaps else "."),
        "",
        f"**Kesimpulan: {'LULUS' if passed else 'BELUM LULUS'} ambang.**"
        + ("" if filled == events_total * len(REVIEWERS) else " (skor belum lengkap)"),
    ]
    return "\n".join(out)


def summarize(_: argparse.Namespace) -> None:
    text = SHEET_FILE.read_text(encoding="utf-8")
    scores = _read_scores(text)
    if not scores:
        sys.exit("No scores filled in yet.")
    recap = _recap(scores)
    start, end = text.index(RECAP_START), text.index(RECAP_END)
    text = text[: start + len(RECAP_START)] + "\n" + recap + "\n" + text[end:]
    SHEET_FILE.write_text(text, encoding="utf-8")
    print(recap)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    gen = sub.add_parser("generate", help="call the live service and write the sheet")
    gen.add_argument(
        "--revision",
        help="Cloud Run revision shown in the sheet (default: from /health)",
    )
    gen.add_argument("--only", nargs="+", help="regenerate only these event ids")
    gen.add_argument("--force", action="store_true", help="overwrite filled scores")
    gen.set_defaults(func=generate)
    sub.add_parser("summarize", help="write the recap from filled scores").set_defaults(
        func=summarize
    )
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
