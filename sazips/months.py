"""Calendar months written as "YYYY-MM", the way the city's files are counted."""

from __future__ import annotations

import calendar


def split(month: str) -> tuple:
    year, number = month.split("-")
    return int(year), int(number)


def shift(month: str, by: int) -> str:
    """The month `by` months after `month`, or before it when `by` is negative."""
    year, number = split(month)
    index = year * 12 + (number - 1) + by
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def days_in(month: str) -> int:
    year, number = split(month)
    return calendar.monthrange(year, number)[1]


def span(first: str, last: str) -> list:
    """Every month from `first` to `last`, both included."""
    out, month = [], first
    while month <= last:
        out.append(month)
        month = shift(month, 1)
    return out


def name(month: str) -> str:
    year, number = split(month)
    return f"{calendar.month_name[number]} {year}"
