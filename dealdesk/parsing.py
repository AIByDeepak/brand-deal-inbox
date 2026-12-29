"""Deterministic parsing of money, dates and usage rights from verbatim text."""
from __future__ import annotations

import math
import re
from datetime import date

_NUM = r"\d[\d,]*(?:\.\d+)?"
_UNIT = r"(?:k|thousand|lakhs?|lacs?|l|million|crores?|cr)"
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
_MULTIPLIER = {"k": 1_000, "t": 1_000, "l": 100_000, "m": 1_000_000, "c": 10_000_000}

_ONES = {w: n for n, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen".split())}
_ONES.update({w: n for n, w in zip(range(20, 100, 10), "twenty thirty forty fifty sixty seventy eighty ninety".split())})
_SCALES = {"thousand": 1_000, "lakh": 100_000, "lakhs": 100_000, "million": 1_000_000,
           "crore": 10_000_000, "crores": 10_000_000}


def _words_to_number(text: str) -> int | None:
    """'one lakh twenty thousand' -> 120000. Needs a scale word, so 'one reel' is not money."""
    total = current = 0
    scaled = False
    for word in re.findall(r"[a-z]+", text.lower()):
        if word in _ONES:
            current += _ONES[word]
        elif word == "hundred" and current:
            current *= 100
            scaled = True
        elif word in _SCALES and current:
            total, current, scaled = total + current * _SCALES[word], 0, True
        elif scaled and word != "and":
            break
        elif word != "and":
            current = 0
    return total + current if scaled else None


def parse_money(text: str | None) -> dict | None:
    """First amount in the text. '1,20,000', '25k' and '3 lakh' all work.
    With no currency symbol, INR is assumed and the assumption is recorded."""
    match = MONEY.search(text or "")
    if not match:
        amount = _words_to_number(text or "")
        if amount is None:
            return None
        unit = re.search(r"\b(inr|rs|rupees|usd|dollars)\b", text.lower())
        return {"amount": amount, "currency": _CURRENCY[unit[1]] if unit else "INR", "currency_assumed": not unit}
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
_MON = (r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|"
        r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?")
_ORD = r"(?:st|nd|rd|th)?"
_RANGE = re.compile(rf"\b(\d{{1,2}}){_ORD}\s*(?:-|–|to|and)\s*(\d{{1,2}}){_ORD}\s+{_MON}", re.I)
_DAY_MONTH = re.compile(rf"\b(\d{{1,2}}){_ORD}\s+(?:of\s+)?{_MON}(?:,?\s+(20\d\d))?", re.I)
_MONTH_DAY = re.compile(rf"\b{_MON}\s+(\d{{1,2}}){_ORD}\b(?:,?\s+(20\d\d))?", re.I)
_ISO = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
_NUMERIC = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d)\b")  # day first, as in India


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
    numeric = [(m[1], m[2], m[3]) for m in _ISO.finditer(text)]
    numeric += [(m[3], m[2], m[1]) for m in _NUMERIC.finditer(text)]
    for year, month, day in numeric:
        try:
            found.append(date(int(year), int(month), int(day)))
        except ValueError:
            pass
    found += [_resolve(int(m[1]), m[2], received, m[3]) for m in _DAY_MONTH.finditer(text)]
    if not found:
        found = [_resolve(int(m[2]), m[1], received, m[3]) for m in _MONTH_DAY.finditer(text)]
    found = sorted(d for d in found if d)
    if not found:
        return None, None
    return (found[0] if len(found) > 1 else None), found[-1]


_DAYS = {"day": 1, "week": 7, "month": 30, "year": 360}


def parse_usage(text: str | None) -> dict | None:
    """'clear' is False when rights are mentioned but we can't tell how far they
    go. Unclear rights are asked about, never treated as acceptable."""
    if not text:
        return None
    low = text.lower()
    months = None
    if m := re.search(r"\b(\d+|[a-z]+)[\s-]+(day|week|month|year)s?\b", low):
        count = int(m[1]) if m[1].isdigit() else {"a": 1, "an": 1, **_ONES}.get(m[1])
        months = math.ceil(count * _DAYS[m[2]] / 30) if count else None
    perpetual = bool(re.search(r"perpetual|perpetuity|forever|lifetime|unlimited|buy-?\s?out|full (?:usage )?rights|"
                               r"ownership|in all media", low))
    whitelisting = bool(re.search(r"whitelist|spark ad|partnership ad|on your handle", low))
    organic = bool(re.search(r"\borganic\b|\bno (?:paid )?(?:ads?|usage|whitelisting)\b", low))
    return {
        "text": text,
        "months": months,
        "perpetual": perpetual,
        "whitelisting": whitelisting,
        "clear": bool(months or perpetual or whitelisting or organic),
    }
