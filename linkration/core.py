"""Pure calculations, separate from system monitoring and storage."""
from dataclasses import dataclass
from datetime import datetime, timezone
from math import ceil

GB = 1_000_000_000
MB = 1_000_000

@dataclass(frozen=True)
class Counters:
    boot: float
    sent: int
    received: int

def counter_delta(previous: Counters, current: Counters) -> tuple[int, int] | None:
    """Return observed traffic or None if continuity cannot be established."""
    if previous.boot != current.boot:
        return None
    sent = current.sent - previous.sent
    received = current.received - previous.received
    return (sent, received) if min(sent, received) >= 0 else None

def budget_summary(limit: int, used: int, expiry: datetime, now: datetime) -> dict:
    if limit <= 0 or used < 0:
        raise ValueError("Invalid budget")
    remaining = max(0, limit - used)
    seconds = (expiry - now).total_seconds()
    days = max(0, ceil(seconds / 86400))
    fraction = used / limit
    return {
        "remaining": remaining,
        "used": used,
        "days": days,
        "allowance": remaining // days if days else 0,
        "percent": fraction * 100,
        "alert": "EXPIRED" if days == 0 else "LIMIT REACHED" if fraction >= 1
                 else "90% WARNING" if fraction >= .9 else "80% WARNING" if fraction >= .8
                 else "OK",
    }

def utc_now() -> datetime:
    return datetime.now(timezone.utc)
