"""Deterministic, transparent warning-sign checks and inline phrase highlights.

These checks are strictly separate from the ML models. They are not features
the classifiers necessarily used, and no single phrase proves malicious intent.
"""

from __future__ import annotations

import re

from app.schemas import HighlightSpan, IndicatorHit

# (code, label, group, regex, detail)
RULES: list[tuple[str, str, str, str, str]] = [
    (
        "urgency",
        "Urgency or deadline pressure",
        "urgency",
        r"\b(urgent|immediately|right now|act now|asap|expires? (?:today|soon|in \d+)|"
        r"within \d+ (?:hours?|minutes?|days?)|final notice|verify now|time[- ]sensitive|do not delay)\b",
        "A short deadline pushes you to act before you can check the claim.",
    ),
    (
        "credential_request",
        "Request for sensitive information",
        "sensitive_info",
        r"\b(password|log ?in (?:details|credentials)|one[- ]time (?:code|password)|\botp\b|"
        r"verification code|security code|\bpin\b|confirm your (?:password|account|details|bank)|"
        r"social security number|card number|cvv|bank account details)\b",
        "Legitimate support staff do not ask for passwords, PINs or one-time codes.",
    ),
    (
        "payment_pressure",
        "Payment or transfer request",
        "sensitive_info",
        r"\b(gift card|wire transfer|bank transfer|processing fee|payment required|"
        r"fee due|crypto(?:currency)?|refund|invoice attached|pay immediately|redelivery fee)\b",
        "Unusual payment methods or small fees are a common way to extract money.",
    ),
    (
        "link_wording",
        "Suspicious URL or link wording",
        "suspicious_url",
        r"(?:\bclick (?:here|the link|below)\b|\b(?:verify|confirm|sign in|log in) (?:at|via|here)\b|"
        r"https?://[^\s<>\"']+|hxxps?://[^\s<>\"']+|www\.[^\s<>\"']+|\bshortened link\b|\bscan (?:this|the) qr\b)",
        "Links and QR codes can mask their true destination. Treat all URLs here as inert text.",
    ),
    (
        "authority_pressure",
        "Authority or impersonation claim",
        "impersonation",
        r"\b(ceo|managing director|hr department|it department|it helpdesk|security team|tax office|"
        r"government agency|legal action|court order|compliance officer|senior management|fraud team|bank staff)\b",
        "Claimed authority is easy to fake and is often used to skip normal verification.",
    ),
    (
        "secrecy",
        "Secrecy or isolation",
        "impersonation",
        r"\b(do not tell|keep this confidential|confidential matter|do not contact|"
        r"bypass|off the record|discreet|between us|handle this personally|speak to no one)\b",
        "Asking you to stay quiet stops colleagues or official desks from verifying the story.",
    ),
    (
        "generic_greeting",
        "Generic greeting or mass wording",
        "urgency",
        r"\b(dear (?:customer|user|account holder|valued|member|colleague|staff)|"
        r"attention (?:all )?staff|dear sir/madam)\b",
        "Broad greetings often indicate a bulk message rather than a tailored communication.",
    ),
    (
        "threat",
        "Threat of loss or account penalty",
        "urgency",
        r"\b(lose access|permanently (?:deleted|closed|disabled)|account will be closed|"
        r"account (?:suspended|locked)|penalt(?:y|ies)|legal consequences|suspend your account|"
        r"will be deactivated|will be frozen)\b",
        "Threats turn uncertainty into panic so you act before checking.",
    ),
    (
        "sender_mismatch",
        "Sender display does not match the claim",
        "impersonation",
        r"",
        "A free-mail address claiming to be an official department deserves independent verification.",
    ),
]

FREE_MAIL_DOMAINS = ("@gmail.com", "@yahoo.com", "@outlook.com", "@hotmail.com", "@icloud.com", "@proton.me")
ORG_WORDS = ("payroll", "security", "support", "admin", "hr", "bank", "it helpdesk", "billing", "official")


def collect_indicators(message_body: str, sender_display: str | None, subject: str | None) -> list[IndicatorHit]:
    text = "\n".join(p for p in (subject, sender_display, message_body) if p)
    hits: list[IndicatorHit] = []
    for code, label, group, pattern, detail in RULES:
        if code == "sender_mismatch":
            continue
        if pattern:
            found = [m.group(0) for m in re.finditer(pattern, text, flags=re.IGNORECASE)]
            if found:
                unique_matches = list(dict.fromkeys(f.strip() for f in found))[:6]
                hits.append(IndicatorHit(
                    code=code,
                    label=label,
                    group=group,
                    detail=detail,
                    matches=unique_matches,
                ))

    sender = (sender_display or "").lower()
    if any(d in sender for d in FREE_MAIL_DOMAINS) and any(w in sender for w in ORG_WORDS):
        hits.append(IndicatorHit(
            code="sender_mismatch",
            label=RULES[-1][1],
            group="impersonation",
            detail=RULES[-1][4],
            matches=[sender_display.strip()] if sender_display else [],
        ))
    return hits


def collect_highlights(message_body: str) -> list[HighlightSpan]:
    """Return non-overlapping character spans inside message_body for safe React highlighting."""
    raw_spans: list[tuple[int, int, str, str]] = []
    for code, _label, group, pattern, _detail in RULES:
        if code == "sender_mismatch" or not pattern:
            continue
        for match in re.finditer(pattern, message_body, flags=re.IGNORECASE):
            if match.end() > match.start():
                raw_spans.append((match.start(), match.end(), group, code))

    raw_spans.sort(key=lambda s: (s[0], -(s[1] - s[0])))
    merged: list[HighlightSpan] = []
    cursor = 0
    for start, end, group, code in raw_spans:
        if start < cursor:
            continue
        merged.append(HighlightSpan(
            start=start,
            end=end,
            text=message_body[start:end],
            group=group,
            code=code,
        ))
        cursor = end
    return merged[:40]


def group_counts(indicators: list[IndicatorHit]) -> dict[str, int]:
    counts = {"urgency": 0, "impersonation": 0, "suspicious_url": 0, "sensitive_info": 0}
    for hit in indicators:
        if hit.group in counts:
            counts[hit.group] += 1
    return counts


def recommended_actions(indicators: list[IndicatorHit], classification: str) -> list[str]:
    actions = [
        "Pause before clicking, replying, scanning or opening any attachment.",
        "Verify the request through an official channel you look up yourself, not a link or number in the message.",
    ]
    codes = {h.code for h in indicators}
    if "credential_request" in codes:
        actions.append("Never share a password, PIN or one-time code, even with someone who claims to be IT or your bank.")
    if "payment_pressure" in codes:
        actions.append("Confirm any payment change or fee demand using a trusted contact number already on file.")
    if "sender_mismatch" in codes:
        actions.append("Inspect the full sender domain rather than the display name.")
    if classification in ("likely_phishing", "suspicious") or len(indicators) >= 3:
        actions.append("Report the message through your organisation's reporting route and delete it after reporting.")
    return actions
