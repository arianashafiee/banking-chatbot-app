"""Natural-language parsing utilities."""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from banking.constants import REWARD_CATEGORIES

NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}

TENS_WORDS = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}

SCALE_WORDS = {
    "hundred": 100,
    "thousand": 1_000,
    "grand": 1_000,
    "million": 1_000_000,
    "billion": 1_000_000_000,
}

MONEY_WORDS = {"dollar", "dollars", "buck", "bucks", "usd"}


def contains_phrase(text: str, phrase: str) -> bool:
    return re.search(rf"(?<![a-z]){re.escape(phrase)}(?![a-z])", text) is not None


def _parse_number_words(tokens: List[str], start: int) -> Tuple[Optional[float], int]:
    total = 0.0
    current = 0.0
    consumed = 0
    has_number = False

    idx = start
    while idx < len(tokens):
        token = tokens[idx]
        next_token = tokens[idx + 1] if idx + 1 < len(tokens) else ""

        if token in NUMBER_WORDS:
            current += NUMBER_WORDS[token]
            has_number = True
        elif token in TENS_WORDS:
            current += TENS_WORDS[token]
            has_number = True
        elif token in {"a", "an"} and next_token in SCALE_WORDS:
            current += 1
            has_number = True
        elif token == "half" and next_token in SCALE_WORDS:
            current += 0.5
            has_number = True
        elif token == "hundred":
            current = (current or 1) * 100
            has_number = True
        elif token in {"thousand", "grand", "million", "billion"}:
            total += (current or 1) * SCALE_WORDS[token]
            current = 0.0
            has_number = True
        elif token in {"and", "of"} and has_number:
            pass
        elif token in MONEY_WORDS and has_number:
            consumed += 1
            break
        else:
            break

        consumed += 1
        idx += 1

    if not has_number:
        return None, 0
    return total + current, consumed


def compact_money_from_text(value: str) -> Optional[float]:
    if not value:
        return None
    cleaned = value.lower().replace("$", "").replace(",", "").strip()
    match = re.search(r"(\d+(?:\.\d+)?)\s*(billion|million|thousand|grand|bn|m|k)?\b", cleaned)
    if match:
        amount = float(match.group(1))
        scale = match.group(2)
        multipliers = {
            "k": 1_000,
            "thousand": 1_000,
            "grand": 1_000,
            "m": 1_000_000,
            "million": 1_000_000,
            "bn": 1_000_000_000,
            "billion": 1_000_000_000,
        }
        if scale:
            amount *= multipliers[scale]
        return round(amount, 2)
    return money_from_text(value)


def money_from_text(text: str) -> Optional[float]:
    lowered = text.lower().replace("-", " ")
    numeric_match = re.search(
        r"\$?\s*((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)\s*"
        r"(billion|million|thousand|grand|bn|m|k)?\b",
        lowered,
    )
    if numeric_match:
        amount = float(numeric_match.group(1).replace(",", ""))
        scale = numeric_match.group(2)
        multipliers = {
            "k": 1_000,
            "thousand": 1_000,
            "grand": 1_000,
            "m": 1_000_000,
            "million": 1_000_000,
            "bn": 1_000_000_000,
            "billion": 1_000_000_000,
        }
        if scale:
            amount *= multipliers[scale]
        return round(amount, 2)

    tokens = re.findall(r"[a-z]+", lowered)
    best_value = None
    best_consumed = 0
    for idx in range(len(tokens)):
        value, consumed = _parse_number_words(tokens, idx)
        if value is not None and consumed > best_consumed:
            best_value = value
            best_consumed = consumed

    if best_value is None:
        return None
    return round(float(best_value), 2)


def number_from_text(text: str) -> Optional[float]:
    return money_from_text(text)


def account_from_text(text: str, default: str = "checking") -> str:
    lowered = text.lower()
    if "saving" in lowered:
        return "savings"
    if "credit" in lowered or "rewards card" in lowered or "reward card" in lowered or "statement credit" in lowered or "card balance" in lowered:
        return "credit"
    if "check" in lowered or "debit" in lowered:
        return "checking"
    return default


def normalize_account_name(value: Optional[str], fallback: str = "checking") -> str:
    if not value:
        return fallback
    value = value.lower().strip()
    if value.startswith("saving"):
        return "savings"
    if value.startswith("credit"):
        return "credit"
    return "checking"


def transfer_accounts_from_text(text: str) -> Tuple[str, str]:
    lowered = text.lower()
    account_pattern = r"(checking|checkings|savings?|credit)(?:\s+account|\s+card)?"
    from_match = re.search(rf"from\s+(?:my\s+|the\s+|your\s+)?{account_pattern}", lowered)
    to_match = re.search(rf"(?:to|into|in)\s+(?:my\s+|the\s+|your\s+)?{account_pattern}", lowered)

    if from_match and to_match:
        source = normalize_account_name(from_match.group(1))
        destination = normalize_account_name(to_match.group(1), "savings")
    else:
        ordered_accounts = [normalize_account_name(match.group(1)) for match in re.finditer(account_pattern, lowered)]
        unique_ordered_accounts = []
        for account in ordered_accounts:
            if account not in unique_ordered_accounts:
                unique_ordered_accounts.append(account)
        if len(unique_ordered_accounts) >= 2:
            source, destination = unique_ordered_accounts[0], unique_ordered_accounts[1]
        else:
            source = normalize_account_name(from_match.group(1) if from_match else None, "checking")
            destination = normalize_account_name(to_match.group(1) if to_match else None, "savings")

    if source == destination:
        destination = "savings" if source == "checking" else "checking"
    return source, destination


def should_transfer_full_balance(text: str) -> bool:
    lowered = text.lower()
    full_balance_phrases = [
        "all",
        "everything",
        "entire balance",
        "full balance",
        "whole balance",
        "entire account",
        "whole account",
        "my checking account",
        "my savings account",
    ]
    return any(contains_phrase(lowered, phrase) for phrase in full_balance_phrases)


def reward_category_from_text(text: str) -> Tuple[str, int]:
    lowered = text.lower()
    for category, multiplier in REWARD_CATEGORIES.items():
        if contains_phrase(lowered, category):
            label = "groceries" if category in {"grocery", "supermarket"} else category
            return label, multiplier
    return "other", 1


def references_rewards_credit_card(text: str) -> bool:
    lowered = text.lower()
    card_words = [
        "credit card",
        "rewards card",
        "reward card",
        "rewards credit",
        "reward credit",
        "cashback card",
        "cash back card",
        "card balance",
        "statement balance",
    ]
    return any(phrase in lowered for phrase in card_words)

