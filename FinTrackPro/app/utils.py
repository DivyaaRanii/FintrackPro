"""Small formatting and date helpers shared across layers."""
from __future__ import annotations
import calendar
from datetime import date
from typing import List, Optional

from app.config import CURRENCY


def format_money(value: float) -> str:
    """Format a number as currency, e.g. ₹1,234.50."""
    return f"{CURRENCY}{value:,.2f}"


def month_key(d: date) -> str:
    """Return 'YYYY-MM' for a date."""
    return d.strftime("%Y-%m")


def last_months(n: int, today: Optional[date] = None) -> List[str]:
    """Return the last ``n`` month keys, oldest first, ending with the current month."""
    today = today or date.today()
    year, month = today.year, today.month
    keys = []
    for _ in range(n):
        keys.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return keys[::-1]


def month_label(key: str) -> str:
    """'2026-12' -> 'December 2026'."""
    return date(int(key[:4]), int(key[5:7]), 1).strftime("%B %Y")


def month_range(key: str) -> tuple[str, str]:
    """First and last ISO date of a 'YYYY-MM' month."""
    y, m = int(key[:4]), int(key[5:7])
    return f"{y:04d}-{m:02d}-01", f"{y:04d}-{m:02d}-{calendar.monthrange(y, m)[1]:02d}"
