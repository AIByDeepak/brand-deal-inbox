"""Draft replies from templates, for the creator to review. Nothing is sent.

Templates, not a model: a draft must never state a wrong number, leak private
details or accept something by accident. The creator's profile is not passed in,
and no template prints a flag's text, which can name her other clients.
"""
from __future__ import annotations

from datetime import date

from .decide import _inr

_LABELS = {
    "instagram_reel": ("Instagram reel", "Instagram reels"),
    "instagram_story": ("Instagram story", "Instagram stories"),
    "instagram_post": ("Instagram post", "Instagram posts"),
    "youtube_integration": ("YouTube integration", "YouTube integrations"),
    "youtube_dedicated_video": ("dedicated YouTube video", "dedicated YouTube videos"),
    "youtube_shoutout": ("YouTube shoutout", "YouTube shoutouts"),
    "other": ("other deliverable", "other deliverables"),
}
_ASK = {
    "deliverables": "What content you need (platform, format and how many)",
    "fee": "Your budget",
    "posting date": "When it needs to go live",
    "usage rights": "Any usage rights or paid-ad use you'd need, and for how long",
}
_ASK_HI = {
    "deliverables": "Aapko kya content chahiye (platform, format, kitne)",
    "fee": "Aapka budget",
    "posting date": "Post kab live karna hai",
    "usage rights": "Kya aap content ko ads mein use karenge, aur kitne time ke liye",
}


def describe(deliverables: list[dict]) -> str:
    parts = [f"{d['quantity']} {_LABELS[d['type']][d['quantity'] > 1]}" for d in deliverables]
    return " + ".join(parts)


def draft(deal: dict, first_name: str, usage_limit: int) -> str | None:
    action, terms = deal["next_step"], deal["terms"]
    if action in ("report", "ignore"):
        return None
    me = first_name
    codes = {f["code"] for f in deal["flags"]}
    asks = [_ASK[m] for m in deal["missing"]]
    hello = f"Hi {terms['contact'] or terms['brand'] + ' team'},"
    work = describe(terms["deliverables"])

    if deal["language"] == "hinglish" and action in ("negotiate", "ask_for_details"):
        lines = [f"Namaste {terms['contact'] or terms['brand'] + ' team'},", "",
                 "Message ke liye dhanyavaad! Mujhe aapke saath collab karne mein interest hai."]
        if action == "negotiate" and deal["counter_inr"]:
            lines.append(f"{work} ke liye mera rate {_inr(deal['counter_inr'])} hai. Kya aap budget badha sakte hain?")
        if deal["missing"]:
            lines += ["", "Yeh details bhi bata dijiye:"] + [f"- {_ASK_HI[m]}" for m in deal["missing"]]
        return "\n".join(lines + ["", "Dhanyavaad,", me])

    if action == "decline":
        body = ["Thank you for thinking of me."]
        if "content_rule_conflict" in codes:
            body.append("This isn't a category I work with, so I'll have to pass.")
        else:
            until = deal.get("exclusive_until") and date.fromisoformat(deal["exclusive_until"])
            body.append("I have an existing commitment in this category, so I can't take this on right now."
                        + (f" It runs until {until:%d %B %Y}, and I'd be happy to talk after that." if until else ""))
    elif action == "negotiate":
        body = [f"Thank you for the offer. I'd like to make this work ({work})."]
        if "gifting_only" in codes:
            body.append(f"I don't do this on a product-only basis. My rate for it is {_inr(deal['counter_inr'])}. "
                        "If there's a budget, or you'd prefer a smaller package, let me know.")
        elif "below_rate" in codes and "fee_reduced" in codes:
            body.append(f"The scope hasn't changed since your first email, so could we go back to the original "
                        f"{_inr(deal['counter_inr'])}?")
        elif "below_rate" in codes:
            body.append(f"My rate for this is {_inr(deal['counter_inr'])}. Can you match that?")
        if "excess_usage_rights" in codes:
            body.append("My fee includes up to 3 months of paid-ad usage. I can't include perpetual rights or ads run "
                        "from my handle in it. Could we limit usage to 3 months? If you need more, tell me the "
                        "duration and channels and I'll quote for it separately."
                        .replace("3 months", f"{usage_limit} months"))
        if "unverified_intermediary" in codes and not terms["brand_wrote_directly"]:
            body.append(f"Before we go further, could you share something from {terms['brand']} confirming that "
                        f"{terms['agency']} represents them?")
        elif "unverified_intermediary" in codes and terms["agency"]:
            body.append(f"{terms['agency']} has also written to me about this campaign. Can you confirm they "
                        "represent you? I'll share billing details after that.")
    elif action == "accept":
        body = [f"Happy to go ahead with {work} for {_inr(terms['fee_inr'])}, on the terms in your email. "
                "Please send the contract and brief so I can review them."]
    else:  # ask_for_details
        body = ["Thank you for reaching out. I'd be glad to hear more."]
        if "impossible_deadline" in codes:
            body = [f"Thank you for reaching out. The date you mention ({terms['deadline']:%d %B}) has already passed. "
                    "Is the campaign still running, and if so, what's the new date?"]
            asks = [a for a in asks if a != _ASK["posting date"]]
        if "unverified_intermediary" in codes and not terms["brand_wrote_directly"]:
            body.append(f"Could you also share something from {terms['brand']} confirming that {terms['agency']} "
                        "represents them?")
        if "attachment_unavailable" in codes:
            body.append("I couldn't view the attached brief. Please paste the main points into an email.")
    text = [hello, "", "\n\n".join(body)]
    if asks and action in ("negotiate", "ask_for_details"):
        text += ["", "Could you also confirm:" if action == "negotiate" else "Could you tell me:"]
        text += [f"- {a}" for a in asks]
    return "\n".join(text + ["", "Best,", me])
