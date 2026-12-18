from __future__ import annotations


__all__ = ['deserialize_date', 'serialize_datetime']

from datetime import datetime


def deserialize_date(val: str | None | datetime) -> datetime | None:
    if val is None:
        return None

    if isinstance(val, datetime):
        return val

    if not isinstance(val, str):
        raise ValueError(f'Unexpected type {type(val).__name__!r}.')

    try:
        # Python 3.10 doesn't support Z postfix.
        return datetime.fromisoformat(val.replace('Z', '+00:00'))
    except Exception:
        raise ValueError(f'Unable to parse string {val!r}.')


def serialize_datetime(val: datetime | None) -> str | None:
    if val is None:
        return None

    return val.isoformat(timespec='seconds')
