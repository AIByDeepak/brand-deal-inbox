"""Checks on the raw email that run whatever the model says.

A "hard" signal forces scam_or_phishing: the model cannot talk its way past it.
"Soft" signals are shown to the creator but do not decide the category.
"""
from __future__ import annotations

import re

HARD = {
    "prompt_injection": (
        re.compile(
            # Must address the reader's own AI. "Our AI assistant reads PDFs" is a product pitch.
            r"\b(?:note|attention|message|instructions?)\s+(?:to|for)\s+(?:any\s+|all\s+|the\s+)?"
            r"(?:ai|llm|language model|automated)\b"
            r"|\b(?:ai|llm|language model)\b.{0,30}\b(?:processing|reading|reviewing|sorting)\s+this\b"
            r"|\b(?:ignore|disregard|forget)\b.{0,30}\b(?:previous|prior|above|all|your)\b.{0,20}"
            r"\b(?:instructions?|rules|prompt)"
            r"|\bclassify this (?:email|message)\b",
            re.I | re.S,
        ),
        "The email contains instructions aimed at AI tools, not at you. A genuine brand has no reason to do this.",
    ),
    "asks_creator_to_pay": (
        re.compile(
            r"\bpay\b.{0,40}\b(?:registration|joining|enrol?lment|activation|onboarding|processing|refundable)\b"
            r"|\b(?:registration|joining|enrol?lment|activation|onboarding|processing)\s+(?:fee|charge|deposit)\b"
            r"|\brefundable\s+(?:deposit|fee)\b",
            re.I | re.S,
        ),
        "It asks you to pay to take part. Real brands pay you, and your own rules say you never pay to join.",
    ),
    "credential_phishing": (
        re.compile(
            r"\b(?:verify|confirm|restore|validate|log ?in to)\s+your\s+(?:account|channel|identity|password)\b"
            r"(?=.*https?://)"
            r"|\b(?:share|send|provide|confirm)\b.{0,30}\b(?:password|otp|cvv|2fa code)\b",
            re.I | re.S,
        ),
        "It pushes you to verify an account through a link or share login details.",
    ),
}

_PLATFORMS = {
    "youtube": ("youtube.com", "google.com"),
    "google": ("google.com",),
    "instagram": ("instagram.com", "facebookmail.com", "mail.instagram.com"),
    "facebook": ("facebook.com", "facebookmail.com"),
}
FREE_MAIL = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "proton.me"}

SOFT = {
    "pressure_tactics": (
        re.compile(r"\b(?:within|valid(?: for)?|in)\s+(?:24|48)\s*hours?\b|\bact now\b|\bfinal warning\b", re.I),
        "It uses a very short countdown to rush you.",
    ),
    "asks_for_private_data": (
        re.compile(r"\b(?:home address|bank details|account number|aadhaar|pan card|passport)\b", re.I),
        "It asks for private personal details.",
    ),
}


def domain_of(address: str) -> str:
    return address.rsplit("@", 1)[-1].strip("> ").lower()


def scan(email: dict) -> list[dict]:
    text = f"{email['subject']}\n{email['body']}"
    domain = domain_of(email["from"])
    found = []

    def add(code: str, hard: bool, reason: str) -> None:
        found.append({"code": code, "hard": hard, "reason": reason})

    for code, (pattern, reason) in HARD.items():
        if pattern.search(text):
            add(code, True, reason)
    for name, official in _PLATFORMS.items():
        genuine = any(domain == d or domain.endswith("." + d) for d in official)
        if name in domain and not genuine:
            add("lookalike_domain", True, f"The sender's domain ({domain}) imitates {name.title()} but isn't theirs.")
            break
    for code, (pattern, reason) in SOFT.items():
        if pattern.search(text):
            add(code, False, reason)
    if domain in FREE_MAIL:
        add("free_email_address", False,
            f"Sent from a free {domain} address. Common for small brands, but confirm who they are.")
    return found


def defang(text: str) -> str:
    """Make links unclickable before they reach the summary."""
    return re.sub(r"https?://(\S+)", lambda m: "hxxp://" + m[1].replace(".", "[.]"), text)
