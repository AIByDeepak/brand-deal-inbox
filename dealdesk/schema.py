"""The contract between "reading" (model or regex) and "deciding" (plain code).

An extractor only reports what an email says. Every *_text field must be copied
word for word from the email, so grounding.py can check it. Amounts, dates and
usage terms are then parsed from that text by code, never by the model.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

INTENTS = (
    "offer",       # proposes specific work and/or compensation
    "interest",    # a brand wants to talk, but nothing concrete
    "newsletter",  # bulk mail, not addressed to this creator as a partner
    "scam",        # fraud, phishing, fee-to-join, manipulation
)

DELIVERABLES = (
    "instagram_reel",
    "instagram_story",
    "instagram_post",
    "youtube_integration",
    "youtube_dedicated_video",
    "youtube_shoutout",
    "other",
)

PRODUCT_CATEGORIES = (
    "smartphones",
    "audio",
    "other_electronics",
    "skincare_beauty",
    "fashion",
    "food_beverage",
    "fitness",
    "gambling_fantasy_sports",
    "crypto_trading",
    "other",
    "unknown",
)

TEXT_FIELDS = ("fee_text", "gift_value_text", "date_text", "usage_text")


@dataclass
class Extraction:
    intent: str = "interest"
    brand: str | None = None
    contact_name: str | None = None
    agency: str | None = None
    product: str | None = None
    product_category: str = "unknown"
    deliverables: list[dict] = field(default_factory=list)  # [{type, quantity}]
    fee_text: str | None = None
    gift_value_text: str | None = None
    date_text: str | None = None
    usage_text: str | None = None
    language: str = "english"  # english | hinglish
    warnings: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, raw: dict) -> "Extraction":
        """Build from untrusted JSON. Unknown keys are ignored and bad enum
        values fall back to a safe default with a warning."""
        if not isinstance(raw, dict):
            raise ValueError("extraction must be a JSON object")
        out = cls()

        def enum(key: str, allowed: tuple, default: str) -> str:
            value = raw.get(key)
            if value in allowed:
                return value
            out.warnings.append(f"invalid {key}: {str(value)[:40]!r}")
            return default

        out.intent = enum("intent", INTENTS, "interest")
        out.product_category = enum("product_category", PRODUCT_CATEGORIES, "unknown")
        out.language = "hinglish" if raw.get("language") == "hinglish" else "english"
        for key in ("brand", "contact_name", "agency", "product", *TEXT_FIELDS):
            value = raw.get(key)
            if isinstance(value, str) and value.strip().lower() not in ("", "null", "none", "n/a"):
                setattr(out, key, value.strip()[:300])
        items = raw.get("deliverables")
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            kind = item.get("type") if item.get("type") in DELIVERABLES else "other"
            try:
                quantity = int(item.get("quantity") or 1)
            except (TypeError, ValueError):
                quantity = 1
            if 1 <= quantity <= 100:
                out.deliverables.append({"type": kind, "quantity": quantity})
        return out

    def to_dict(self) -> dict:
        return asdict(self)
