"""Normalize user messages: synonyms, typos, and vague phrasing."""
from __future__ import annotations

import re
from typing import Optional, Tuple

# Common banking synonyms → canonical wording the rest of the pipeline expects.
SYNONYM_REPLACEMENTS = [
    (r"\bcheckings?\b", "checking"),
    (r"\bsaving account\b", "savings account"),
    (r"\bsaving\b", "savings"),
    (r"\beveryday account\b", "checking"),
    (r"\bmain account\b", "checking"),
    (r"\bmove funds\b", "transfer"),
    (r"\bmove money\b", "transfer"),
    (r"\bsend funds\b", "transfer"),
    (r"\bsend money\b", "transfer"),
    (r"\bshift funds\b", "transfer"),
    (r"\bshift money\b", "transfer"),
    (r"\bput money\b", "transfer"),
    (r"\bput cash\b", "transfer"),
    (r"\bwire funds\b", "transfer"),
    (r"\bwire money\b", "transfer"),
    (r"\bmove cash\b", "transfer"),
    (r"\bmove dollars\b", "transfer"),
    (r"\bmove bucks\b", "transfer"),
    (r"\bcan you move\b", "transfer"),
    (r"\bi want to move\b", "transfer"),
    (r"\bi need to move\b", "transfer"),
    (r"\bplease move\b", "transfer"),
    (r"\bcan you transfer\b", "transfer"),
    (r"\bi want to transfer\b", "transfer"),
    (r"\bshow balances\b", "what are my current balances"),
    (r"\bshow balance\b", "what is my account balance"),
    (r"\bmy balances\b", "what are my current balances"),
    (r"\baccount summary\b", "what are my current balances"),
    (r"\bhow much do i have\b", "what are my current balances"),
    (r"\bhow much money\b", "what are my current balances"),
    (r"\bfrozen card\b", "freeze my card"),
    (r"\bblocked card\b", "freeze my card"),
    (r"\bnot working\b", "not working"),
    (r"\bwon't work\b", "won't work"),
    (r"\bdoesn't work\b", "doesn't work"),
]

VAGUE_TOPIC_EXPANSIONS = {
    "card": "my card is not working",
    "cards": "my card is not working",
    "money": "what are my current balances",
    "account": "what are my current balances",
    "accounts": "what are my current balances",
    "transfer": "transfer money from checking to savings",
    "move": "transfer money from checking to savings",
    "payment": "card payment issue",
    "payments": "card payment issue",
    "balance": "what is my account balance",
    "balances": "what are my current balances",
    "pin": "my pin is blocked",
    "atm": "atm support",
    "virtual": "my virtual card is not working",
    "contactless": "contactless not working",
    "refund": "request a refund",
    "rewards": "show my rewards points",
    "points": "show my rewards points",
    "loan": "apply for a personal loan",
    "top up": "top up my checking account",
    "topup": "top up my checking account",
    "savings": "transfer money to savings",
    "checking": "what is my checking balance",
    "blah money thing": "what are my current balances",
    "money thing": "what are my current balances",
    "bank stuff": "what are my current balances",
    "help me": "help",
    "something wrong": "something is wrong with my account",
}


def normalize_user_message(text: str) -> str:
    """Apply synonym and phrasing normalization."""
    normalized = text.lower().strip()
    normalized = normalized.replace("$", " $ ")
    normalized = re.sub(r"\s+", " ", normalized)
    for pattern, replacement in SYNONYM_REPLACEMENTS:
        normalized = re.sub(pattern, replacement, normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def expand_vague_user_message(text: str, context: Optional[str] = None) -> Tuple[str, bool]:
    """Expand short or vague messages using topic hints and prior context."""
    raw = text.strip()
    lowered = raw.lower().strip()

    if context and _is_vague(lowered):
        return f"{context.strip()} {raw.strip()}".strip(), True

    for key, expansion in VAGUE_TOPIC_EXPANSIONS.items():
        if lowered in {key, f"my {key}", f"about {key}", f"about my {key}"}:
            return expansion, True

    if lowered.endswith("?") and len(lowered.split()) <= 4:
        cleaned = lowered.rstrip("?").strip()
        if cleaned in VAGUE_TOPIC_EXPANSIONS:
            return VAGUE_TOPIC_EXPANSIONS[cleaned], True

    return raw, False


def _is_vague(text: str) -> bool:
    if not text or len(text) < 3:
        return True
    tokens = re.findall(r"[a-z']+", text)
    if len(tokens) <= 2:
        return True
    vague_phrases = [
        "money thing", "card thing", "bank stuff", "not sure", "something wrong",
        "having issues", "need help", "can you help", "what about", "blah",
        "idk", "unsure", "confused", "problem with", "issue with", "help me",
    ]
    return any(phrase in text for phrase in vague_phrases)


def prepare_user_message(text: str, context: Optional[str] = None) -> Tuple[str, str, bool]:
    """Return (raw, normalized, was_expanded) for downstream parsing/classification."""
    expanded, was_expanded = expand_vague_user_message(text, context)
    normalized = normalize_user_message(expanded)
    return text, normalized, was_expanded
