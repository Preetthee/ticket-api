"""Rule-based ticket classifier."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable


# Keyword rules per case type. Order matters: first match wins.
CASE_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("wrong_transfer", ("wrong number", "wrong transfer", "transferred to", "wrong department")),
    ("payment_failed", ("payment failed", "failed but", "money deducted", "amount deducted", "deducted but", "payment not received")),
    ("refund_request", ("refund", "money back", "return my money", "reimburse")),
    ("phishing", ("otp", "pin", "password", "cvv", "share otp", "share pin", "share password")),
]


@dataclass(frozen=True)
class Classification:
    case_type: str
    severity: str
    department: str
    agent_summary: str
    human_review_required: bool
    confidence: float


SEVERITY_BY_CASE = {
    "phishing": "critical",
    "payment_failed": "high",
    "refund_request": "high",
    "wrong_transfer": "medium",
    "other": "low",
}

DEPARTMENT_BY_CASE = {
    "phishing": "fraud_and_security",
    "payment_failed": "payments_and_billing",
    "refund_request": "billing_and_refunds",
    "wrong_transfer": "customer_service",
    "other": "general_support",
}


def _matches(message: str, keywords: Iterable[str]) -> tuple[bool, str | None]:
    lowered = message.lower()
    for kw in keywords:
        # Word-boundary match for short tokens like "otp" / "pin" / "refund".
        if len(kw) <= 4:
            if re.search(rf"\b{re.escape(kw)}\b", lowered):
                return True, kw
        else:
            if kw in lowered:
                return True, kw
    return False, None


def _case_type(message: str) -> tuple[str, str | None]:
    for case, keywords in CASE_RULES:
        hit, kw = _matches(message, keywords)
        if hit:
            return case, kw
    return "other", None


def _confidence(case_type: str, matched_keyword: str | None, message: str) -> float:
    if case_type == "other":
        return 0.60
    # Exact keyword match with a reasonable-length message is high confidence.
    base = 0.85 if matched_keyword and len(matched_keyword) >= 5 else 0.78
    # Longer messages dilute the signal a bit.
    if len(message) > 240:
        base -= 0.05
    return round(max(0.5, min(base, 0.95)), 2)


def _human_review(case_type: str, severity: str, confidence: float) -> bool:
    if case_type == "phishing":
        return True
    if case_type == "other":
        return True
    if severity in {"critical", "high"} and confidence < 0.8:
        return True
    return False


def _summary(case_type: str, message: str, channel: str, ticket_id: str) -> str:
    snippet = message.strip()
    if len(snippet) > 140:
        snippet = snippet[:137].rstrip() + "..."
    templates = {
        "wrong_transfer": f"Ticket {ticket_id} from {channel} reports being routed to the wrong line. Message: \"{snippet}\"",
        "payment_failed": f"Ticket {ticket_id} from {channel} reports a failed/deducted payment. Message: \"{snippet}\"",
        "refund_request": f"Ticket {ticket_id} from {channel} is requesting a refund. Message: \"{snippet}\"",
        "phishing": f"Ticket {ticket_id} from {channel} contains suspected phishing content (OTP/PIN/password request). Message: \"{snippet}\"",
        "other": f"Ticket {ticket_id} from {channel} requires manual triage. Message: \"{snippet}\"",
    }
    return templates[case_type]


def classify(
    *,
    ticket_id: str,
    channel: str,
    locale: str,
    message: str,
) -> Classification:
    case_type, kw = _case_type(message)
    severity = SEVERITY_BY_CASE[case_type]
    department = DEPARTMENT_BY_CASE[case_type]
    confidence = _confidence(case_type, kw, message)
    human_review = _human_review(case_type, severity, confidence)
    summary = _summary(case_type, message, channel, ticket_id)
    # `locale` is accepted for API contract parity; rules are language-agnostic
    # for now and could be extended per-locale later.
    _ = locale
    return Classification(
        case_type=case_type,
        severity=severity,
        department=department,
        agent_summary=summary,
        human_review_required=human_review,
        confidence=confidence,
    )