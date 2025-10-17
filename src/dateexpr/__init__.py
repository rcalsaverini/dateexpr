"""Top-level package for dateexpr.

This module exports the primary types used by consumers of the package.
Use :class:`DateParam` for fields that should accept flexible date expressions
and convert them to concrete ``datetime`` or ``date`` objects when needed.

Example::

    from dateexpr import DateParam, QueryWindow
    window = QueryWindow(start="2025-10-17", end="+P1D")
    start_dt, end_dt = window.resolved_interval(tz="UTC")

"""

from .dateexpr import (
    DateExpr,
    DateExprAdapter,
    DateParam,
    QueryWindow,
    RelativeDuration,
)

__all__ = [
    "DateExpr",
    "DateExprAdapter",
    "DateParam",
    "QueryWindow",
    "RelativeDuration",
]
