"""Deterministic parsing of money, dates and usage rights from verbatim text."""
from __future__ import annotations

import re
from datetime import date

_NUM = r"\d[\d,]*(?:\.\d+)?"
_UNIT = r"(?:k|lakhs?|lacs?|l|crores?|cr)"
MONEY = re.compile(
    rf"(?P<cur>INR|USD|EUR|GBP|Rs\.?|₹|\$|€|£)\s*(?P<a>{_NUM})\s*(?P<ua>{_UNIT})?\b"
    rf"|\b(?P<b>{_NUM})\s*(?P<ub>{_UNIT})\b"
    rf"|\b(?P<c>{_NUM})\s*(?P<curc>INR|USD|EUR|GBP|rupees|dollars)\b",
    re.I,
)
_CURRENCY = {
    "inr": "INR", "rs": "INR", "₹": "INR", "rupees": "INR",
    "usd": "USD", "$": "USD", "dollars": "USD",
    "eur": "EUR", "€": "EUR", "gbp": "GBP", "£": "GBP",
}
_MULTIPLIER = {"k": 1_000, "l": 100_000, "c": 10_000_000}


def parse_money(text: str | None) -> dict | None:
    """First amount in the text. '1,20,000', '25k' and '3 lakh' all work.
    With no currency symbol, INR is assumed and the assumption is recorded."""
    match = MONEY.search(text or "")
    if not match:
        return None
    number = match["a"] or match["b"] or match["c"]
    unit = (match["ua"] or match["ub"] or "").lower()
    symbol = (match["cur"] or match["curc"] or "").lower().rstrip(".")
    amount = float(number.replace(",", "")) * _MULTIPLIER.get(unit[:1], 1)
    return {
        "amount": int(amount) if amount.is_integer() else amount,
        "currency": _CURRENCY.get(symbol, "INR"),
        "currency_assumed": not symbol,
    }


def to_inr(money: dict | None, usd_rate: float) -> int | None:
    """None when we have no exchange rate, so callers must handle it."""
    if not money:
        return None
    rate = {"INR": 1, "USD": usd_rate}.get(money["currency"])
    return round(money["amount"] * rate) if rate else None


_MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
_ORD = r"(?:st|nd|rd|th)?"
_RANGE = re.compile(rf"\b(\d{{1,2}}){_ORD}\s*(?:-|–|to|and)\s*(\d{{1,2}}){_ORD}\s+{_MON}", re.I)
_DAY_MONTH = re.compile(rf"\b(\d{{1,2}}){_ORD}\s+(?:of\s+)?{_MON}(?:,?\s+(20\d\d))?", re.I)
_MONTH_DAY = re.compile(rf"\b{_MON}\s+(\d{{1,2}}){_ORD}\b(?:,?\s+(20\d\d))?", re.I)
_ISO = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")


def _resolve(day: int, month: str, received: date, year: str | None = None) -> date | None:
    """Emails rarely give a year: pick the one closest to the received date, so
    'by 1 November' in a 10 November email is last week, not next year."""
    number = _MONTHS.index(month[:3].lower()) + 1
    years = [int(year)] if year else [received.year - 1, received.year, received.year + 1]
    options = []
    for y in years:
        try:
            options.append(date(y, number, day))
        except ValueError:
            pass
    return min(options, key=lambda d: abs((d - received).days)) if options else None


def parse_dates(text: str | None, received: date) -> tuple[date | None, date | None]:
    """(start, end) of the posting window. A single date is an end date."""
    text = text or ""
    if m := _RANGE.search(text):
        return _resolve(int(m[1]), m[3], received), _resolve(int(m[2]), m[3], received)
    found = []
    for m in _ISO.finditer(text):
        try:
            found.append(date(int(m[1]), int(m[2]), int(m[3])))
        except ValueError:
            pass
    found += [_resolve(int(m[1]), m[2], received, m[3]) for m in _DAY_MONTH.finditer(text)]
    if not found:
        found = [_resolve(int(m[2]), m[1], received, m[3]) for m in _MONTH_DAY.finditer(text)]
    found = sorted(d for d in found if d)
    if not found:
        return None, None
    return (found[0] if len(found) > 1 else None), found[-1]


def parse_usage(text: str | None) -> dict | None:
    if not text:
        return None
    low = text.lower()
    months = re.search(r"(\d+)\s*-?\s*(month|year)", low)
    return {
        "text": text,
        "months": int(months[1]) * (12 if months[2] == "year" else 1) if months else None,
        "perpetual": bool(re.search(r"perpetual|perpetuity|forever|lifetime|unlimited|in all media", low)),
        "whitelisting": bool(re.search(r"whitelist|spark ad|partnership ad|on your handle", low)),
    }
