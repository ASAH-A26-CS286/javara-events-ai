"""Time helpers: UTC timestamps and WIB formatting (API contract §1.4).

Payload timestamps are UTC ISO 8601; text read by humans (chat replies,
captions) writes event times in WIB (Asia/Jakarta, UTC+7, no DST), e.g.
"Sabtu, 5 Desember 2026 pukul 10.00 WIB".
"""

from datetime import UTC, datetime, timedelta, timezone

WIB = timezone(timedelta(hours=7))

_DAYS_ID = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
_MONTHS_ID = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)


def utc_now_iso(millis: bool = False) -> str:
    """Current UTC time as ISO 8601 with a Z suffix."""
    now = datetime.now(UTC)
    if millis:
        return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")


def format_wib(iso_value: str | None) -> str | None:
    """Format an ISO 8601 timestamp as Indonesian WIB text.

    Returns None when the input is missing or unparseable, so callers can
    fall back to a reply without a date instead of failing the request.
    """
    if not iso_value:
        return None
    try:
        parsed = datetime.fromisoformat(iso_value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    wib = parsed.astimezone(WIB)
    return (
        f"{_DAYS_ID[wib.weekday()]}, {wib.day} {_MONTHS_ID[wib.month - 1]} "
        f"{wib.year} pukul {wib.hour:02d}.{wib.minute:02d} WIB"
    )
