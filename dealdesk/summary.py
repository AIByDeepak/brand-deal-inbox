"""The Markdown summary the creator reads."""
from __future__ import annotations

from .decide import _inr
from .drafts import describe
from .safety import defang

_STEP = {"accept": "Accept", "negotiate": "Negotiate", "ask_for_details": "Ask for details",
         "decline": "Decline", "ignore": "Ignore", "report": "Report"}


def _priority(deal: dict) -> tuple:
    """Money at stake with a clock running comes first."""
    codes = {f["code"] for f in deal["flags"]}
    order = {"accept": 0, "negotiate": 1, "ask_for_details": 2, "decline": 3}
    return ("tight_timeline" not in codes, order.get(deal["next_step"], 9), -(deal["terms"]["fee_inr"] or 0))


def _terms(deal: dict) -> str:
    t, parts = deal["terms"], []
    if t["deliverables"]:
        parts.append(describe(t["deliverables"]))
    if t["fee"]:
        original = "" if t["fee"]["currency"] == "INR" else f"{t['fee']['currency']} {t['fee']['amount']:,}"
        inr = _inr(t["fee_inr"]) if t["fee_inr"] is not None else ""
        parts.append(f"{original} (about {inr})" if original and inr else original or inr)
    elif t["payment_type"] == "gifting":
        parts.append("free product only")
    if t["date_text"]:
        parts.append(t["date_text"])
    if t["usage"]:
        parts.append(f"usage: {t['usage']['text'].rstrip('.')}")
    return "; ".join(parts) or "No concrete terms given"


def render(result: dict, profile: dict) -> str:
    deals = result["deals"]
    live = sorted((d for d in deals if d["category"] in ("deal_offer", "needs_more_info")), key=_priority)
    declined = [d for d in deals if d["category"] == "not_a_fit"]
    danger = [d for d in deals if d["category"] == "scam_or_phishing"]
    spam = [d for d in deals if d["category"] == "spam"]
    ready = [d for d in live if d["next_step"] == "accept"]

    out = [f"# Brand inbox for {profile['name'].split()[0]}, {result['today']}", ""]
    out.append(f"{len(result['emails'])} emails, {len(live)} live conversations. "
               + (f"{len(ready)} ready to accept as is. " if ready else "None is ready to accept as is. ")
               + f"{len(danger)} dangerous emails to avoid." )
    if result["extractor"] == "rules":
        out += ["", "> Produced by the offline regex baseline, not a language model."]
    for note in result["errors"] + result["profile_warnings"]:
        out += ["", f"> Note: {note}"]

    out += ["", "## Needs your attention", ""]
    for n, d in enumerate(live, 1):
        out += [f"### {n}. {d['terms']['brand']}: {_STEP[d['next_step']].lower()}", "", d["why"], "",
                f"**The deal:** {_terms(d)}  ", f"**Emails:** {', '.join(d['email_ids'])}", ""]
        out += [f"- {f['reason']}" for f in d["flags"]]
        out += ["", "<details><summary>Draft reply (review before sending)</summary>", "",
                "```text", d["draft_reply"], "```", "", "</details>", ""]
    if declined:
        out += ["## Politely decline", ""]
        for d in declined:
            reason = next(f["reason"] for f in d["flags"] if f["code"].endswith("_conflict"))
            out += [f"### {d['terms']['brand']} ({', '.join(d['email_ids'])})", "", f"{_terms(d)}. {reason}", "",
                    "<details><summary>Draft reply (review before sending)</summary>", "",
                    "```text", d["draft_reply"], "```", "", "</details>", ""]
    if danger:
        out += ["## Do not reply or click", ""]
        for d in danger:
            sender = d["terms"]["contact_email"]
            out.append(f"- **{sender}** ({d['email_ids'][0]}): " + " ".join(f["reason"] for f in d["flags"]))
        out.append("")
    if spam:
        out += ["## Ignored", ""] + [f"- {d['terms']['contact_email']} ({d['email_ids'][0]})" for d in spam] + [""]
    return defang("\n".join(out))
