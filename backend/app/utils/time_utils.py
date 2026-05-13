from datetime import UTC, datetime


def utc_timestamp() -> float:
    return datetime.now(UTC).timestamp()


def iso_now() -> str:
    return datetime.now(UTC).isoformat()
