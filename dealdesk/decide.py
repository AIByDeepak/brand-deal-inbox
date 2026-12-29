"""Plain-code decisions: grouping, latest terms, risk flags, category, next step.

Nothing here calls a model. Given the same extractions, the output is the same.
"""
from __future__ import annotations

import re
from datetime import date, datetime

from .parsing import parse_dates, parse_money, parse_usage, to_inr
from .safety import FREE_MAIL, domain_of
from .schema import PRODUCT_CATEGORIES, Extraction

# Which product categories a free-text content rule forbids.
RULE_KEYWORDS = {
    "gambling_fantasy_sports": r"gambl|betting|fantasy",
    "crypto_trading": r"crypto|trading",
}
# Backstop on the raw text, in case the extractor picks the wrong category.
CATEGORY_BACKSTOP = {
    "gambling_fantasy_sports": r"fantasy (?:cricket|football|sports?|league)|betting|casino|rummy|satta",
    "crypto_trading": r"crypto|bitcoin|trading tips?",
    "smartphones": r"smartphone",
}


def usd_rate(profile: dict) -> float:
    m = re.search(r"1 USD\s*=\s*([\d.]+)", profile.get("currency_note", ""))
    if not m:
        raise ValueError("creator_profile.currency_note must contain '1 USD = <number>'")
    return float(m[1])


def usage_limit_months(profile: dict) -> int:
    m = re.search(r"(\d+)\s*month", profile.get("usage_rights_policy", ""))
    return int(m[1]) if m else 0


def profile_warnings(profile: dict) -> list[str]:
    """Rules this code cannot enforce. Shown to the creator, never skipped silently."""
    out = []
    for rule in profile.get("content_rules", []):
        known = any(re.search(p, rule, re.I) for p in RULE_KEYWORDS.values()) or re.search(r"never pays", rule, re.I)
        if not known:
            out.append(f"I can't check this rule automatically, please check it yourself: {rule}")
    for item in profile.get("current_exclusivity", []):
        if item["category"] not in PRODUCT_CATEGORIES:
            out.append(f"I can't check the {item['brand']} exclusivity automatically (category: {item['category']}).")
    return out


def brand_key(ex: Extraction, email: dict) -> str:
    name = ex.brand or domain_of(email["from"]).split(".")[0]
    return re.sub(r"[^a-z0-9]", "", name.lower())


def group(items: list[dict]) -> list[list[dict]]:
    """One thread per brand, or per company domain, since a follow-up may shorten
    the brand name. Agencies are matched by brand only: one agency domain can
    write for many brands. Emails already judged scam or spam always stand
    alone, so a scam that names a real brand cannot change that brand's deal.
    Known limit: two separate campaigns from one brand are merged."""
    threads: dict[str, list[dict]] = {}
    by_domain: dict[str, str] = {}
    for item in sorted(items, key=lambda i: i["email"]["received_at"]):
        email = item["email"]
        alone = item["hard"] or item["ex"].intent in ("scam", "newsletter")
        key = f"solo:{email['id']}" if alone else brand_key(item["ex"], email)
        domain = domain_of(email["from"])
        if not alone and not item["ex"].agency and domain not in FREE_MAIL:
            key = by_domain.setdefault(domain, key)
        threads.setdefault(key, []).append(item)
    return list(threads.values())


def merge_terms(thread: list[dict], profile: dict) -> dict:
    """Latest stated value wins, field by field. Fee history is kept."""
    rate = usd_rate(profile)
    direct = next((i for i in thread if not i["ex"].agency), None)  # the brand itself, if it has written
    lead = (direct or thread[0])["email"]["from"]
    terms: dict = {
        "brand": None, "contact": None, "contact_email": lead, "agency": None,
        "product": None, "product_category": "unknown", "deliverables": [], "fee": None, "fee_inr": None,
        "gift_value": None, "payment_type": None, "window_start": None, "deadline": None, "date_text": None,
        "usage": None, "fee_history": [], "fee_unread": None,
    }
    for item in thread:
        ex, email = item["ex"], item["email"]
        received = datetime.strptime(email["received_at"][:10], "%Y-%m-%d").date()
        for key in ("brand", "product"):
            terms[key] = terms[key] or getattr(ex, key)
        if ex.product_category != "unknown":
            terms["product_category"] = ex.product_category
        if domain_of(email["from"]) == domain_of(lead) and not (direct and ex.agency):
            terms["contact"] = ex.contact_name or terms["contact"]
        terms["agency"] = ex.agency or terms["agency"]
        if ex.deliverables:
            terms["deliverables"] = ex.deliverables
        if fee := parse_money(ex.fee_text):
            terms["fee"], terms["fee_inr"] = fee, to_inr(fee, rate)
            terms["fee_history"].append({"email": email["id"], **fee, "inr": terms["fee_inr"],
                                         "deliverables": terms["deliverables"]})
            terms["fee_unread"] = None
        elif ex.fee_text:
            terms["fee_unread"] = ex.fee_text
        if gift := parse_money(ex.gift_value_text):
            terms["gift_value"] = gift
        if ex.date_text:
            start, end = parse_dates(ex.date_text, received)
            terms.update(date_text=ex.date_text, window_start=start, deadline=end)
        if usage := parse_usage(ex.usage_text):
            terms["usage"] = usage
    terms["brand"] = terms["brand"] or domain_of(lead)
    terms["brand_wrote_directly"] = direct is not None
    if terms["fee"]:
        terms["payment_type"] = "cash"
    elif terms["gift_value"] or any(i["ex"].gift_value_text for i in thread):
        terms["payment_type"] = "gifting"
    return terms


def standard_rate(deliverables: list[dict], profile: dict) -> tuple[int, list[str]]:
    """(total at the creator's base rates, deliverables with no rate)."""
    rates, total, unpriced = profile["base_rates_inr"], 0, []
    for d in deliverables:
        if d["type"] in rates:
            total += rates[d["type"]] * d["quantity"]
        else:
            unpriced.append(d["type"])
    return total, unpriced


def _flag(code: str, reason: str, severity: str = "medium") -> dict:
    return {"code": code, "severity": severity, "reason": reason}


def _inr(amount: float) -> str:
    """Indian digit grouping: 120000 -> ₹1,20,000."""
    s = str(round(amount))
    head, tail = s[:-3], s[-3:]
    return "₹" + (re.sub(r"(?<=\d)(?=(?:\d\d)+$)", ",", head) + "," if head else "") + tail


def assess(thread: list[dict], profile: dict) -> dict:
    today = date.fromisoformat(profile["today"])
    terms = merge_terms(thread, profile)
    raw = "\n".join(f"{i['email']['subject']}\n{i['email']['body']}" for i in thread)
    flags = [_flag(s["code"], s["reason"], "high" if s["hard"] else "low")
             for s in {s["code"]: s for i in thread for s in i["signals"]}.values()]
    result = {
        "email_ids": [i["email"]["id"] for i in thread],
        "last_received": thread[-1]["email"]["received_at"],
        "language": thread[-1]["ex"].language if len(thread) == 1 else "english",
        "terms": terms, "flags": flags, "standard_rate_inr": None, "counter_inr": None, "missing": [],
    }

    def finish(category: str, action: str, why: str) -> dict:
        result.update(category=category, next_step=action, why=why)
        return result

    # 1. Scam and spam: no terms are reported, because nothing in them is real.
    if any(i["hard"] or i["ex"].intent == "scam" for i in thread):
        if not any(i["hard"] for i in thread):
            flags.append(_flag("model_suspects_scam", "The language model judged this to be a scam. "
                               "No fixed check confirmed it, so take a quick look yourself.", "high"))
        for key in ("deliverables", "fee_history"):
            terms[key] = []
        for key in ("fee", "fee_inr", "gift_value", "payment_type", "window_start", "deadline", "date_text", "usage",
                    "fee_unread"):
            terms[key] = None
        return finish("scam_or_phishing", "report", "Don't reply, pay, or click anything. Report it and delete it.")
    if all(i["ex"].intent == "newsletter" for i in thread):
        return finish("spam", "ignore", "Bulk mail with no offer in it.")

    # 2. Conflicts with the creator's rules or existing deals.
    categories = {terms["product_category"]} | {c for c, p in CATEGORY_BACKSTOP.items() if re.search(p, raw, re.I)}
    blocked = False
    for rule in profile.get("content_rules", []):
        for category, pattern in RULE_KEYWORDS.items():
            if category in categories and re.search(pattern, rule, re.I):
                flags.append(_flag("content_rule_conflict", f"Breaks your rule: “{rule}”", "high"))
                blocked = True
    for item in profile.get("current_exclusivity", []):
        until = date.fromisoformat(item["until"])
        if item["category"] in categories and (terms["deadline"] or today) <= until:
            flags.append(_flag("exclusivity_conflict",
                               f"You're exclusive to {item['brand']} for {item['category']} until {until:%d %b %Y}.", "high"))
            result["exclusive_until"] = until.isoformat()
            blocked = True

    # 3. Price against the rate card.
    total, unpriced = standard_rate(terms["deliverables"], profile)
    result["standard_rate_inr"] = total or None
    fee = terms["fee_inr"]
    below = False
    if terms["fee"] and fee is None:
        flags.append(_flag("unknown_currency", f"No exchange rate on file for {terms['fee']['currency']}."))
    if terms["fee"] and terms["fee"]["currency_assumed"]:
        flags.append(_flag("currency_assumed", "No currency was stated. I assumed INR.", "low"))
    if terms["fee_unread"]:
        flags.append(_flag("fee_unreadable", f"They mention a fee I couldn't read as a number: "
                           f"“{terms['fee_unread']}”. Check the email."))
    if unpriced:
        flags.append(_flag("no_rate_on_file", f"Your rate card has no price for: {', '.join(unpriced)}.", "low"))
    if fee is not None and total and fee < total:
        below = True
        flags.append(_flag("below_rate", f"Offer is {_inr(fee)}; your rate for this work is {_inr(total)} "
                           f"({round(100 * (total - fee) / total)}% below)."))
    # Only compare offers for the same work: a lower fee for less work is not a cut.
    history = [h["inr"] for h in terms["fee_history"]
               if h["inr"] is not None and h["deliverables"] == terms["deliverables"]]
    if history and history[-1] < max(history):
        flags.append(_flag("fee_reduced", f"They first offered {_inr(max(history))}, then cut it to {_inr(history[-1])} "
                           "for the same work."))
    if terms["payment_type"] == "gifting":
        value = to_inr(terms["gift_value"], usd_rate(profile))
        worth = f"product worth {_inr(value)}" if value else "free product"
        flags.append(_flag("gifting_only", f"No cash: {worth}" +
                           (f" for work you'd charge {_inr(total)} for." if total else ".")))

    # 4. Usage rights.
    limit, usage = usage_limit_months(profile), terms["usage"]
    excess_usage = bool(usage and (usage["perpetual"] or usage["whitelisting"] or (usage["months"] or 0) > limit))
    if excess_usage:
        what = "Perpetual usage" if usage["perpetual"] else (
            f"{usage['months']} months of usage" if (usage["months"] or 0) > limit else "Usage")
        extra = " plus running ads from your handle (whitelisting)" if usage["whitelisting"] else ""
        flags.append(_flag("excess_usage_rights", f"{what}{extra}. Your rate only covers {limit} months of paid ads; "
                           "anything more must be priced separately.", "high"))

    # 5. Timing.
    impossible = bool(terms["deadline"] and terms["deadline"] < today)
    if impossible:
        flags.append(_flag("impossible_deadline", f"They want it live by {terms['deadline']:%d %b %Y}, "
                           "which has already passed.", "high"))
    else:
        nearest = terms["window_start"] or terms["deadline"]
        if nearest and (nearest - today).days <= 7:
            days = (nearest - today).days
            when = f"starts in {days} days" if days > 0 else "is already open"
            flags.append(_flag("tight_timeline", f"The posting window {when} ({nearest:%d %b})."))

    # 6. Who is writing.
    domains = {domain_of(i["email"]["from"]) for i in thread}
    if terms["agency"] or len(domains) > 1:
        flags.append(_flag("unverified_intermediary",
                           f"{terms['agency'] or 'Another sender'} says it represents {terms['brand']}. Check with "
                           f"{terms['brand']} at {terms['contact_email']} before sending GST or bank details."
                           if terms["brand_wrote_directly"] else
                           f"{terms['agency']} says it represents {terms['brand']}. Verify that before sharing details."))
    if re.search(r"\battach(?:ed|ment)\b", raw, re.I):
        flags.append(_flag("attachment_unavailable", "It mentions an attachment I can't see. Ask for the brief as "
                           "plain text, and don't open unexpected files.", "low"))

    if blocked:
        return finish("not_a_fit", "decline", "Real offer, but it conflicts with your rules or an existing deal.")

    # 7. What is still unknown.
    compensation = terms["fee"] or terms["payment_type"] == "gifting"
    missing = result["missing"]
    if not terms["deliverables"]:
        missing.append("deliverables")
    if not compensation:
        missing.append("fee")
    relative = re.search(r"\b(?:within|after|of)\b.*\b(?:deliver|receiv|receipt|sign|approv)", terms["date_text"] or "", re.I)
    if impossible or not (terms["deadline"] or relative):
        missing.append("posting date")
    if not usage or not usage["clear"]:
        missing.append("usage rights")
    if not terms["deliverables"] or not compensation:
        return finish("needs_more_info", "ask_for_details", f"Could be real, but they haven't told you: {', '.join(missing)}.")

    # 8. Next step. Accept is only reachable when every check above is clean.
    if impossible:
        return finish("deal_offer", "ask_for_details", "The money may work, but the date can't. Ask if there's a new one.")
    if below or excess_usage or terms["payment_type"] == "gifting":
        result["counter_inr"] = max([total, *history]) or None
        reasons = [text for bad, text in ((below, "the fee is below your rate"),
                                          (terms["payment_type"] == "gifting", "there's no cash payment"),
                                          (excess_usage, "the usage rights go too far")) if bad]
        return finish("deal_offer", "negotiate", "Worth a reply, but " + " and ".join(reasons) + ".")
    if terms["product_category"] == "unknown":
        # Never accept a product we could not check against exclusivities and rules.
        flags.append(_flag("product_unclear", "I couldn't tell what kind of product this is, so I couldn't check it "
                           "against your exclusivity and content rules."))
        return finish("deal_offer", "ask_for_details", "The price looks fine, but check what the product is first.")
    if missing or unpriced or fee is None or any(f["code"] == "unverified_intermediary" for f in flags):
        return finish("deal_offer", "ask_for_details", "The price looks fine. Confirm the open points before you say yes.")
    return finish("deal_offer", "accept", "Meets your rate and breaks none of your rules.")
