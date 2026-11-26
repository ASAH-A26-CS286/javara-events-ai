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


def to_wib(value: datetime) -> datetime:
    """Convert to WIB; a naive datetime is treated as UTC (contract §1.4)."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(WIB)


def format_date_id(value: datetime) -> str:
    """WIB date in Indonesian, e.g. 'Sabtu, 5 Desember 2026'."""
    wib = to_wib(value)
    return (
        f"{_DAYS_ID[wib.weekday()]}, {wib.day} {_MONTHS_ID[wib.month - 1]} {wib.year}"
    )


def format_time_id(value: datetime) -> str:
    """WIB clock time in Indonesian style, e.g. '10.00' (no 'WIB' suffix)."""
    wib = to_wib(value)
    return f"{wib.hour:02d}.{wib.minute:02d}"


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
    return f"{format_date_id(parsed)} pukul {format_time_id(parsed)} WIB"
