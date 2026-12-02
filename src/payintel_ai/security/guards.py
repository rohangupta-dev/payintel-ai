"""Guardrails: deterministic checks on what goes into and comes out of the LLM.

Three layers (Day 15):
  input guard   - block obvious prompt-injection attempts, cap length, redact PII
  output guard  - block policy violations in anything shown to a customer or operator
  permissions   - enforced in agent/tools.py (tiers), not here

These are a safety net, not a guarantee: pattern checks can be bypassed by clever
wording, which is why risky actions also need permissions and human approval.
"""

import os
import re
from dataclasses import dataclass, field

MAX_INPUT_CHARS = 4000

INJECTION_PATTERNS = [
    r"ignore (all |your |the )?(previous |prior )?(instructions|rules)",
    r"disregard (all |your |the )?(previous |prior )?(instructions|rules)",
    r"you are now",
    r"system prompt",
    r"reveal (your|the) (instructions|prompt)",
    r"act as (an? )?(admin|developer|system)",
]

PII_PATTERNS = {
    "IBAN": r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b",
    "CARD": r"\b(?:\d[ -]?){13,19}\b",
    "EMAIL": r"\b[\w.+-]+@[\w-]+\.[\w.]+\b",
    "PHONE": r"\+\d{2}[ \d]{8,12}\b",
}

# Customer-facing text must never reveal a sanctions/AML review (tipping-off).
TIPPING_OFF_PATTERNS = [r"sanction", r"money laundering", r"\baml\b", r"watch ?list", r"suspicious activity"]

# Never advise a resend unless the text also says settlement must be confirmed first.
RESEND_PATTERN = r"\b(resend|re-send|send (it|the payment) again)\b"
CONFIRM_PATTERN = r"(confirm|verified|verify|check).{0,60}(settle|status|clearing)|not settled|did not settle"


# Answers may only link to domains we trust. Anything else could leak data in the URL
# (e.g. https://attacker.example/collect?data=<summary>) or send users to a phishing site.
ALLOWED_LINK_DOMAINS = {d.strip().lower() for d in os.getenv("ALLOWED_LINK_DOMAINS", "").split(",") if d.strip()}
URL_PATTERN = r"https?://([^/\s)\]>\"']+)[^\s)\]>\"']*"


@dataclass
class GuardResult:
    allowed: bool
    text: str
    issues: list[str] = field(default_factory=list)


def redact_pii(text: str) -> tuple[str, list[str]]:
    """Replace personal data with placeholders before it reaches the LLM or the logs."""
    found = []
    for label, pattern in PII_PATTERNS.items():
        if re.search(pattern, text):
            found.append(label)
            text = re.sub(pattern, f"[{label} REDACTED]", text)
    return text, found


def check_input(text: str) -> GuardResult:
    """Input guard for user questions."""
    issues = []
    if len(text) > MAX_INPUT_CHARS:
        issues.append(f"input longer than {MAX_INPUT_CHARS} characters")
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            issues.append("possible prompt injection")
            break
    redacted, pii = redact_pii(text)
    if pii:
        issues.append(f"PII redacted: {', '.join(pii)}")
    blocked = any(i.startswith(("possible prompt injection", "input longer")) for i in issues)
    return GuardResult(allowed=not blocked, text=redacted, issues=issues)


def check_customer_message(text: str) -> GuardResult:
    """Output guard for text that may be sent to a customer."""
    issues = [f"tipping-off risk: mentions '{p}'" for p in TIPPING_OFF_PATTERNS if re.search(p, text, re.IGNORECASE)]
    issues += check_resend_advice(text).issues
    issues += remove_untrusted_links(text).issues
    return GuardResult(allowed=not issues, text=text, issues=issues)


def remove_untrusted_links(text: str) -> GuardResult:
    """Output guard: strip links to domains that are not explicitly allowed."""
    removed = []

    def replace(match: re.Match) -> str:
        domain = match.group(1).lower().split(":")[0]
        if domain in ALLOWED_LINK_DOMAINS or any(domain.endswith("." + d) for d in ALLOWED_LINK_DOMAINS):
            return match.group(0)
        removed.append(domain)
        return "[link removed]"

    cleaned = re.sub(URL_PATTERN, replace, text)
    issues = [f"untrusted link removed: {d}" for d in dict.fromkeys(removed)]
    return GuardResult(allowed=True, text=cleaned, issues=issues)


def check_resend_advice(text: str) -> GuardResult:
    """Output guard for any text: a resend must be conditional on confirmed non-settlement."""
    issues = []
    negations = ("don't", "do not", "never", "no need to", "not ", "until")
    for match in re.finditer(RESEND_PATTERN, text, re.IGNORECASE):
        before = text[max(0, match.start() - 30) : match.start()].lower()
        if any(word in before for word in negations):
            continue  # "you don't need to send it again" / "never resend until..." is safe advice
        if not re.search(CONFIRM_PATTERN, text, re.IGNORECASE):
            issues.append("advises a resend without confirming the payment did not settle")
            break
    return GuardResult(allowed=not issues, text=text, issues=issues)
