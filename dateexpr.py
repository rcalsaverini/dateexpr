from __future__ import annotations

"""
Flexible date expression parsing for Pydantic models.

This module defines helper functions and Pydantic models to represent and
serialise various kinds of date/time expressions. Supported inputs
include RFC-3339 datetimes, ISO-8601 dates, ISO-8601 durations, simple
relative durations (like "+2d" or "-3h"), and a handful of keywords
("now", "today", etc.).

The main type exported is :class:`DateParam`, which wraps a union of
variants and exposes methods to resolve to concrete dates/datetimes
and to serialise values for API payloads.
"""

import re
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal, Optional, Union

from dateutil.relativedelta import relativedelta
from pydantic import BaseModel, Field, field_serializer, field_validator
from zoneinfo import ZoneInfo

__all__ = [
    "DateExpr",
    "DateExprAdapter",
    "DateParam",
    "QueryWindow",
    "AbsoluteDateTime",
    "AbsoluteDate",
    "RelativeDuration",
    "KeywordDate",
]

# Regular expressions for parsing
_RFC3339_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+\-]\d{2}:\d{2})$"
)
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ISO_DURATION_RE = re.compile(
    r"^[+\-]?P(?=(?:\d+Y|\d+M|\d+W|\d+D|T|\Z))"
    r"(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)W)?(?:(\d+)D)?"
    r"(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?$"
)
_SIMPLE_REL_RE = re.compile(r"^[+\-]?\d+\s*[smhdwMy]$", re.IGNORECASE)

# Keyword expressions
KEYWORDS = {
    "now",
    "today",
    "yesterday",
    "tomorrow",
    "start_of_day",
    "end_of_day",
    "start_of_month",
    "end_of_month",
}


def _parse_rfc3339_dt(value: str) -> datetime:
    """Parse a timezone-aware RFC-3339 datetime string."""
    s = value
    if value.endswith("Z"):
        s = value[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _parse_iso_duration(value: str) -> relativedelta:
    """Parse an ISO-8601 duration string into a relativedelta."""
    sign = -1 if value.startswith("-") else 1
    s = value[1:] if value.startswith(('+', '-')) else value
    m = _ISO_DURATION_RE.match(s)
    if not m:
        raise ValueError(f"Invalid ISO-8601 duration: {value}")
    years, months, weeks, days, hours, minutes, seconds = m.groups()
    rd = relativedelta(
        years=int(years) if years else 0,
        months=int(months) if months else 0,
        weeks=int(weeks) if weeks else 0,
        days=int(days) if days else 0,
        hours=int(hours) if hours else 0,
        minutes=int(minutes) if minutes else 0,
        seconds=float(seconds) if seconds else 0.0,
    )
    return rd * sign


def _parse_simple_rel(value: str) -> relativedelta:
    """Parse a shorthand relative duration like "+2d" or "-3h"."""
    s = value.strip()
    sign = -1 if s.startswith("-") else 1
    if s[0] in '+-':
        s = s[1:]
    import re as _re
    num = int(_re.findall(r"\d+", s)[0])
    unit = _re.findall(r"[a-zA-Z]+", s)[0]
    mapping = {
        's': 'seconds',
        'm': 'minutes',
        'h': 'hours',
        'd': 'days',
        'w': 'weeks',
        'M': 'months',
        'y': 'years',
    }
    key = mapping.get(unit)
    if not key:
        raise ValueError(f"Unknown unit in relative spec: {unit}")
    kwargs = {key: num * sign}
    return relativedelta(**kwargs)


def _normalize_keyword(keyword: str, now: datetime) -> datetime | date:
    """Resolve keyword expressions relative to ``now``."""
    kw = keyword.lower()
    if kw == "now":
        return now
    if kw == "today":
        return now.date()
    if kw == "yesterday":
        return (now - timedelta(days=1)).date()
    if kw == "tomorrow":
        return (now + timedelta(days=1)).date()
    if kw == "start_of_day":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if kw == "end_of_day":
        return now.replace(hour=23, minute=59, second=59, microsecond=999999)
    if kw == "start_of_month":
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if kw == "end_of_month":
        first_next = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) + relativedelta(months=1)
        return first_next - timedelta(microseconds=1)
    raise ValueError(f"Unknown keyword: {keyword}")


class AbsoluteDateTime(BaseModel):
    """Concrete RFC-3339 datetime expression."""

    kind: Literal['datetime'] = 'datetime'
    dt: datetime

    @field_serializer('dt')
    def _serialize_dt(self, v: datetime) -> str:
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        return v.astimezone(timezone.utc).isoformat(timespec='seconds')


class AbsoluteDate(BaseModel):
    """Concrete ISO calendar date expression."""

    kind: Literal['date'] = 'date'
    d: date

    @field_serializer('d')
    def _serialize_date(self, v: date) -> str:
        return v.isoformat()


class RelativeDuration(BaseModel):
    """Relative duration expression stored as an ISO string."""

    kind: Literal['duration'] = 'duration'
    iso: str
    _delta: relativedelta | None = None

    @field_validator('iso')
    @classmethod
    def _validate_iso(cls, v: str) -> str:
        if _ISO_DURATION_RE.match(v) or _SIMPLE_REL_RE.match(v):
            return v
        raise ValueError(
            'Expected ISO-8601 duration (e.g. P3D, PT2H) or simple ±Nd|Nh|Nm|Ns'
        )

    @property
    def delta(self) -> relativedelta:
        if self._delta is None:
            if _ISO_DURATION_RE.match(self.iso):
                self._delta = _parse_iso_duration(self.iso)
            else:
                self._delta = _parse_simple_rel(self.iso)
        return self._delta

    @field_serializer('iso')
    def _serialize_iso(self, v: str) -> str:
        return v


class KeywordDate(BaseModel):
    """Keyword expression for relative dates and times."""

    kind: Literal['keyword'] = 'keyword'
    keyword: Literal[
        'now',
        'today',
        'yesterday',
        'tomorrow',
        'start_of_day',
        'end_of_day',
        'start_of_month',
        'end_of_month',
    ]


# Discriminated union of the variants.
DateExpr = Annotated[
    Union[AbsoluteDateTime, AbsoluteDate, RelativeDuration, KeywordDate],
    Field(discriminator='kind'),
]


class DateExprAdapter(BaseModel):
    """Adapter to coerce raw inputs into ``DateExpr`` variants."""

    value: DateExpr

    @classmethod
    def coerce(cls, x) -> DateExpr:
        if isinstance(x, datetime):
            if x.tzinfo is None:
                x = x.replace(tzinfo=timezone.utc)
            return AbsoluteDateTime(dt=x)
        if isinstance(x, date) and not isinstance(x, datetime):
            return AbsoluteDate(d=x)
        if isinstance(x, str):
            xs = x.strip()
            if xs in KEYWORDS:
                return KeywordDate(keyword=xs)  # type: ignore[arg-type]
            if _RFC3339_RE.match(xs):
                return AbsoluteDateTime(dt=_parse_rfc3339_dt(xs))
            if _ISO_DATE_RE.match(xs):
                return AbsoluteDate(d=date.fromisoformat(xs))
            if _ISO_DURATION_RE.match(xs) or _SIMPLE_REL_RE.match(xs):
                return RelativeDuration(iso=xs)
            relaxed = xs.lower().replace('in ', '+').replace(' ', '')
            if relaxed.endswith('days'):
                relaxed = relaxed.replace('days', 'd')
            if relaxed.endswith('day'):
                relaxed = relaxed.replace('day', 'd')
            if _SIMPLE_REL_RE.match(relaxed):
                return RelativeDuration(iso=relaxed)
            raise ValueError(f'Unrecognised date expression: {x}')
        raise TypeError(f'Unsupported type for DateExpr: {type(x)}')


class DateParam(BaseModel):
    """High-level Pydantic field type for date expressions."""

    expr: DateExpr

    @field_validator('expr', mode='before')
    @classmethod
    def _coerce_expr(cls, v):
        return DateExprAdapter.coerce(v)

    def resolve(
        self,
        *,
        ref: Optional[datetime] = None,
        tz: str | timezone = 'UTC',
    ) -> datetime | date:
        zone = ZoneInfo(tz) if isinstance(tz, str) else tz
        now = (ref or datetime.now(tz=zone)).astimezone(zone)
        expr = self.expr
        if isinstance(expr, AbsoluteDateTime):
            return expr.dt.astimezone(zone)
        if isinstance(expr, AbsoluteDate):
            return expr.d
        if isinstance(expr, RelativeDuration):
            return now + expr.delta
        if isinstance(expr, KeywordDate):
            val = _normalize_keyword(expr.keyword, now)
            if isinstance(val, datetime) and val.tzinfo is None:
                val = val.replace(tzinfo=zone)
            return val
        raise RuntimeError('Unknown DateExpr variant')

    def to_api(
        self,
        *,
        prefer_absolute: bool = True,
        tz: str | timezone = 'UTC',
    ) -> str:
        zone = ZoneInfo(tz) if isinstance(tz, str) else tz
        expr = self.expr
        if isinstance(expr, AbsoluteDateTime):
            iso = expr.dt.astimezone(zone).isoformat(timespec='seconds')
            if iso.endswith('+00:00'):
                iso = iso[:-6] + 'Z'
            return iso
        if isinstance(expr, AbsoluteDate):
            return expr.d.isoformat()
        if isinstance(expr, RelativeDuration):
            return expr.iso
        if isinstance(expr, KeywordDate):
            if prefer_absolute:
                resolved = self.resolve(tz=zone)
                if isinstance(resolved, datetime):
                    return resolved.isoformat(timespec='seconds')
                return resolved.isoformat()
            return expr.keyword
        raise RuntimeError('Unknown DateExpr variant')


class QueryWindow(BaseModel):
    """Model holding a start and end ``DateParam`` defining an interval."""

    start: DateParam
    end: DateParam

    @field_validator('start', 'end', mode='before')
    @classmethod
    def _coerce_params(cls, v):
        if isinstance(v, DateParam):
            return v
        return DateParam(expr=v)

    def resolved_interval(
        self, *, tz: str | timezone = 'UTC'
    ) -> tuple[datetime | date, datetime | date]:
        return (self.start.resolve(tz=tz), self.end.resolve(tz=tz))

    @field_serializer('start', 'end')
    def _serialize_dateparam(self, v: DateParam):
        return v.to_api()