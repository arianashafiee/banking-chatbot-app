"""Request-type detection from natural language."""
from __future__ import annotations

import re

from banking.parsing.text import (
    contains_phrase,
    money_from_text,
    references_rewards_credit_card,
    transfer_accounts_from_text,
)


def has_account_transfer_route(text: str) -> bool:
    """True when the user describes moving money between named accounts."""
    lowered = text.lower()
    account = r"(?:checking|checkings|savings?|credit)(?:\s+account|\s+card)?"
    if re.search(
        rf"\bfrom\s+(?:my\s+|the\s+|your\s+)?{account}\b.+\b(?:to|into)\s+(?:my\s+|the\s+|your\s+)?{account}\b",
        lowered,
    ):
        return True
    if re.search(
        rf"\b(?:checking|checkings|savings?)\b.+\b(?:to|into)\b.+\b(?:checking|checkings|savings?)\b",
        lowered,
    ):
        return True
    # "put/send/move $X from checking to savings" even when "put" looks like a deposit verb.
    if money_from_text(lowered) is not None and "from" in lowered and re.search(r"\b(to|into)\b", lowered):
        try:
            source, destination = transfer_accounts_from_text(lowered)
            if source != destination and source in {"checking", "savings", "credit"}:
                return True
        except Exception:
            pass
    return False


def is_transfer_request(text: str) -> bool:
    """Recognize transfers between accounts even when the user says move/shift/send without 'money'."""
    lowered = text.lower()
    if has_account_transfer_route(lowered):
        return True

    account_terms_found = len(set(re.findall(r"\b(checking|checkings|savings?|credit)\b", lowered))) >= 2
    transfer_verbs = [
        "transfer", "move", "send", "shift", "wire", "relocate", "move all", "move everything",
        "move funds", "move money", "send funds", "send money", "shift funds", "shift money",
    ]
    explicit_direction = bool(
        re.search(
            r"\bfrom\b.+\b(to|into)\b|\b(checking|savings?)\b.+\b(to|into)\b.+\b(checking|savings?)\b",
            lowered,
        )
    )
    single_account_transfer = bool(
        re.search(r"\b(transfer|move|send|shift|wire)\b", lowered)
        and (
            re.search(r"\b(to|into)\s+(?:my\s+|the\s+|your\s+)?(?:checking|savings?)\b", lowered)
            or re.search(r"\bfrom\s+(?:my\s+|the\s+|your\s+)?(?:checking|savings?)\b", lowered)
        )
    )
    return (
        any(contains_phrase(lowered, verb) for verb in transfer_verbs)
        and (account_terms_found or explicit_direction or single_account_transfer)
    )

def is_full_credit_payoff_request(text: str) -> bool:
    lowered = text.lower()
    full_payoff_phrases = [
        "pay off",
        "payoff",
        "pay in full",
        "pay it off",
        "pay my full",
        "pay the full",
        "full balance",
        "entire balance",
        "whole balance",
        "all of it",
        "pay all",
        "pay everything",
        "zero balance",
        "balance is zero",
        "nothing owed",
        "nothing is owed",
        "no balance owed",
        "so i owe nothing",
        "so nothing is owed",
    ]
    return any(phrase in lowered for phrase in full_payoff_phrases)


def is_balance_request(text: str) -> bool:
    """Catch common balance/check-account synonyms without stealing action requests."""
    lowered = text.lower().strip()

    # Do not treat active commands as simple balance lookups.
    action_words = [
        "transfer", "move", "send", "zelle", "wire", "deposit", "add money", "put money",
        "add $", "add", "put $", "put", "fund", "top up", "load",
        "withdraw", "take out", "pay", "redeem", "charge", "purchase", "buy", "spend",
        "freeze", "lock", "unlock", "deactivate", "activate", "loan", "borrow", "dispute",
        "travel notice", "order checks", "schedule", "appointment",
    ]
    if any(phrase in lowered for phrase in action_words):
        return False

    balance_phrases = [
        "balance",
        "balances",
        "current balance",
        "current balances",
        "account balance",
        "account balances",
        "all balances",
        "show balances",
        "show my balances",
        "show my accounts",
        "all my accounts",
        "my accounts",
        "current accounts",
        "account summary",
        "account overview",
        "account snapshot",
        "account status",
        "how much money do i have",
        "how much do i have",
        "how much is in my account",
        "how much is in checking",
        "how much is in savings",
        "money in my accounts",
        "available funds",
        "available money",
        "current funds",
        "funds available",
        "what do i have",
        "what are my totals",
        "where do my accounts stand",
        "what is owed",
        "what do i owe",
        "amount owed",
        "available credit",
        "credit limit",
    ]
    return any(contains_phrase(lowered, phrase) for phrase in balance_phrases)



def is_deposit_request(text: str) -> bool:
    """Recognize deposit/add-money wording even when the user omits the word money."""
    lowered = text.lower()
    if has_account_transfer_route(lowered):
        return False
    if references_rewards_credit_card(lowered):
        return False
    if any(phrase in lowered for phrase in ["loan", "borrow", "pay", "payment", "redeem", "charge", "purchase", "buy", "spend"]):
        return False
    if "from" in lowered and re.search(r"\b(to|into)\b", lowered):
        return False
    has_amount = money_from_text(lowered) is not None
    deposit_verbs = [
        "deposit", "add", "put", "place", "load", "fund", "top up", "credit", "stash",
        "increase", "put in", "put into", "add to", "add into"
    ]
    account_terms = [
        "checking", "savings", "saving", "debit", "debit card", "bank account", "account", "cash account"
    ]
    return has_amount and any(contains_phrase(lowered, verb) for verb in deposit_verbs) and any(term in lowered for term in account_terms)


def is_withdraw_request(text: str) -> bool:
    """Recognize withdrawal wording with flexible phrasing."""
    lowered = text.lower()
    if references_rewards_credit_card(lowered):
        return False
    has_amount = money_from_text(lowered) is not None
    withdraw_verbs = [
        "withdraw", "take out", "remove", "pull out", "get cash", "cash out", "take cash", "deduct"
    ]
    account_terms = ["checking", "savings", "saving", "account", "atm", "cash"]
    return has_amount and any(phrase in lowered for phrase in withdraw_verbs) and any(term in lowered for term in account_terms)


def is_credit_purchase_request(text: str) -> bool:
    """Recognize spending/charging on the rewards credit card.

    This must be checked before credit-card payments so messages like
    "I spent $500 on groceries on my rewards card" are treated as
    purchases that increase the amount owed, not payments that reduce it.
    """
    lowered = text.lower()
    if not references_rewards_credit_card(lowered):
        return False
    purchase_words = [
        "spent", "spend", "charge", "charged", "purchase", "purchased",
        "buy", "bought", "use my credit card", "use my rewards card",
        "used my credit card", "used my rewards card", "swipe", "swiped"
    ]
    merchant_or_category_words = [
        "groceries", "grocery", "restaurant", "restaurants", "travel", "gas",
        "coffee", "store", "amazon", "target", "walmart", "uber", "hotel",
        "flight", "dining", "food"
    ]
    return (
        money_from_text(lowered) is not None
        and (any(phrase in lowered for phrase in purchase_words)
             or any(phrase in lowered for phrase in merchant_or_category_words))
    )


def is_credit_payment_request(text: str) -> bool:
    """Recognize rewards/credit-card payments, including 'add money to card' wording."""
    lowered = text.lower()
    if not references_rewards_credit_card(lowered):
        return False
    if is_credit_purchase_request(lowered):
        return False
    payment_words = [
        "pay", "payment", "pay off", "payoff", "pay in full", "add", "add money", "put money",
        "make a payment", "pay down", "zero", "nothing owed", "full balance", "statement balance",
        "pay toward", "pay to", "pay my", "pay the"
    ]
    return any(phrase in lowered for phrase in payment_words)

