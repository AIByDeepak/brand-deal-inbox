"""inbox -> safety scan -> extract -> group -> assess -> draft"""
from __future__ import annotations

from . import decide, drafts, safety
from .extract import LLMError, RulesExtractor


def run(inbox: list[dict], profile: dict, extractor) -> dict:
    items, errors = [], []
    for email in inbox:
        signals = safety.scan(email)
        try:
            ex = extractor.extract(email)
        except LLMError as err:
            # One failed call must not lose an email: fall back, and say so.
            errors.append(f"{email['id']}: model failed, used regex baseline ({err})")
            ex = RulesExtractor().extract(email)
        items.append({"email": email, "ex": ex, "signals": signals, "hard": any(s["hard"] for s in signals)})

    first_name, usage_limit = profile["name"].split()[0], decide.usage_limit_months(profile)
    deals = []
    for thread in decide.group(items):
        deal = decide.assess(thread, profile)
        deal["draft_reply"] = drafts.draft(deal, first_name, usage_limit)
        deals.append(deal)
    deals.sort(key=lambda d: d["last_received"])
    for number, deal in enumerate(deals, 1):
        deal["deal_id"] = f"D-{number:02d}"

    by_email = {eid: deal for deal in deals for eid in deal["email_ids"]}
    emails = [{
        "id": i["email"]["id"],
        "from": i["email"]["from"],
        "category": by_email[i["email"]["id"]]["category"],
        "deal_id": by_email[i["email"]["id"]]["deal_id"],
        "extraction": i["ex"].to_dict(),
    } for i in items]
    return {
        "extractor": extractor.name,
        "model": extractor.model,
        "today": profile["today"],
        "emails": emails,
        "deals": deals,
        "profile_warnings": decide.profile_warnings(profile),
        "errors": errors,
        "stats": dict(extractor.stats),
    }
