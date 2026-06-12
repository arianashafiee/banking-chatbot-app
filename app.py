"""
Banking Chatbot Demo
--------------------
A Streamlit web app that turns a Banking77-style intent classification idea
into an interactive mock banking assistant.

Run:
    streamlit run app.py
"""

from __future__ import annotations

import html
import math
import re
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


# -----------------------------
# Data models and mock database
# -----------------------------

@dataclass
class Account:
    name: str
    account_type: str
    last4: str
    balance: float
    interest_rate: float = 0.0
    credit_limit: float = 0.0


@dataclass
class Transaction:
    id: str
    timestamp: str
    action: str
    account: str
    amount: float
    note: str
    balance_after: float


DEFAULT_ACCOUNTS: Dict[str, Account] = {
    "checking": Account("Everyday Checking", "checking", "1042", 1575.25, 0.0),
    "savings": Account("High-Yield Savings", "savings", "8891", 4250.00, 4.10),
    # In this demo, a negative credit balance means the customer owes money.
    "credit": Account("Rewards Credit Card", "credit", "7318", -318.47, 0.0, 2500.00),
}

DEFAULT_CARDS = {
    "debit": {"last4": "4421", "status": "active", "linked_account": "checking"},
    "credit": {"last4": "7318", "status": "active", "linked_account": "credit"},
}

DEFAULT_REWARDS = {
    "points": 12_850,
    "point_value": 0.01,
    "history": [
        {
            "timestamp": "2026-06-01 09:15 AM",
            "action": "Earned",
            "points": 450,
            "value": 4.50,
            "note": "Mock grocery purchase bonus",
        },
        {
            "timestamp": "2026-05-28 02:10 PM",
            "action": "Redeemed",
            "points": -2_500,
            "value": -25.00,
            "note": "Statement credit redemption",
        },
    ],
}

ROUTING_NUMBER = "021000021"
MOCK_SUPPORT_NUMBER = "1-800-555-BANK"
REWARD_CATEGORIES = {
    "groceries": 3,
    "grocery": 3,
    "supermarket": 3,
    "restaurants": 2,
    "restaurant": 2,
    "dining": 2,
    "travel": 2,
    "hotel": 2,
    "flight": 2,
    "gas": 2,
    "fuel": 2,
    "other": 1,
}


# -----------------------------
# Session state helpers
# -----------------------------

def initialize_state() -> None:
    if "accounts" not in st.session_state:
        st.session_state.accounts = {k: asdict(v) for k, v in DEFAULT_ACCOUNTS.items()}
    if "cards" not in st.session_state:
        st.session_state.cards = {k: v.copy() for k, v in DEFAULT_CARDS.items()}
    if "rewards" not in st.session_state:
        st.session_state.rewards = {
            "points": DEFAULT_REWARDS["points"],
            "point_value": DEFAULT_REWARDS["point_value"],
            "history": [item.copy() for item in DEFAULT_REWARDS["history"]],
        }
    if "transactions" not in st.session_state:
        st.session_state.transactions = []
    if "active_loans" not in st.session_state:
        st.session_state.active_loans = []
    if "loan_offer" not in st.session_state:
        st.session_state.loan_offer = None
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Hi! I’m your mock banking assistant. I can manage checking, savings, cards, "
                    "rewards, loan inquiries, transfers, payments, transaction history, routing info, "
                    "bill pay, travel notices, and common banking questions."
                ),
            }
        ]
    if "loan_inquiry" not in st.session_state:
        st.session_state.loan_inquiry = empty_loan_inquiry()
    if "last_intent" not in st.session_state:
        st.session_state.last_intent = "none yet"
    if "last_prompt" not in st.session_state:
        st.session_state.last_prompt = "none yet"


def empty_loan_inquiry() -> Dict[str, Optional[float]]:
    return {
        "active": False,
        "loan_type": None,
        "amount": None,
        "income_low": None,
        "income_high": None,
        "credit_score": None,
    }


def reset_demo() -> None:
    for key in [
        "accounts",
        "cards",
        "rewards",
        "transactions",
        "messages",
        "loan_inquiry",
        "loan_offer",
        "active_loans",
        "last_intent",
        "last_prompt",
    ]:
        st.session_state.pop(key, None)
    initialize_state()


def now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %I:%M %p")


def add_transaction(action: str, account: str, amount: float, note: str) -> None:
    balance_after = st.session_state.accounts[account]["balance"]
    st.session_state.transactions.insert(
        0,
        asdict(
            Transaction(
                id=str(uuid.uuid4())[:8],
                timestamp=now_stamp(),
                action=action,
                account=account,
                amount=round(amount, 2),
                note=note,
                balance_after=round(balance_after, 2),
            )
        ),
    )


def add_reward_history(action: str, points: int, value: float, note: str) -> None:
    st.session_state.rewards["history"].insert(
        0,
        {
            "timestamp": now_stamp(),
            "action": action,
            "points": points,
            "value": round(value, 2),
            "note": note,
        },
    )


def clean_bot_response(text: object) -> str:
    """Remove Markdown emphasis markers from bot text before showing it in the custom chat UI."""
    cleaned = str(text)
    cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"__(.*?)__", r"\1", cleaned, flags=re.DOTALL)
    cleaned = cleaned.replace("**", "")
    return cleaned


# -----------------------------
# Natural-language parsing
# -----------------------------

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
    if references_rewards_credit_card(lowered):
        return False
    if any(phrase in lowered for phrase in ["loan", "borrow", "pay", "payment", "redeem", "charge", "purchase", "buy", "spend"]):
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


def is_transfer_request(text: str) -> bool:
    """Recognize transfers between accounts even when the user says move/shift/send without 'money'."""
    lowered = text.lower()
    account_terms_found = len(set(re.findall(r"\b(checking|checkings|savings?|credit)\b", lowered))) >= 2
    transfer_verbs = ["transfer", "move", "send", "shift", "wire", "move all", "move everything"]
    explicit_direction = bool(re.search(r"\bfrom\b.+\b(to|into)\b|\b(checking|savings?)\b.+\b(to|into)\b.+\b(checking|savings?)\b", lowered))
    return any(contains_phrase(lowered, verb) for verb in transfer_verbs) and (account_terms_found or explicit_direction)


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


def smart_general_response(text: str) -> str:
    """Useful fallback without asking a clarification question."""
    lowered = text.lower().strip()
    if lowered in {"hi", "hello", "hey", "yo"}:
        return (
            "Hi — I can help with mock banking tasks like balances, deposits, withdrawals, transfers, "
            "credit-card payments, rewards, loan pre-qualification, bill pay, routing info, disputes, and travel notices. "
            "Try: `what are my current balances` or `add $300,000 to my checking account`."
        )
    if money_from_text(lowered) is not None:
        return (
            "I found an amount in your message. Use it with an action like: "
            "`deposit $300,000 into checking`, `transfer $300 from checking to savings`, "
            "`withdraw $50 from savings`, or `pay $100 to my rewards card`."
        )
    return help_response()

def clarification_response(text: str) -> str:
    lowered = text.lower().strip()
    if lowered in {"hi", "hello", "hey", "yo"}:
        return (
            "Hi — I can help with mock banking tasks. Try asking for current balances, "
            "depositing or withdrawing money, transferring funds, paying a credit card, "
            "redeeming rewards, starting a loan inquiry, or showing transactions."
        )

    return (
        "I’m not completely sure which banking action you want. Do you want me to check balances, "
        "deposit or withdraw money, transfer funds, pay a credit card or bill, manage rewards, "
        "start a loan inquiry, or show transactions?\n\n"
        "Examples: `what are my current balances`, `transfer $50 from checking to savings`, "
        "`pay off my rewards card`, `redeem $25 cashback`, or `apply for a personal loan`."
    )


# -----------------------------
# Intent routing
# -----------------------------

def detect_intent(text: str) -> str:
    lowered = text.lower().strip()
    normalized_card_text = re.sub(r"\b(debit|credit|rewards?)\s+card\b", "card", lowered)

    # High-priority natural-language checks for common phrasing/synonyms.
    # These catch messages such as "add $300,000 to my checking account" where
    # the user did not include the exact phrase "add money".
    if is_full_credit_payoff_request(lowered) and references_rewards_credit_card(lowered):
        return "credit_payment"
    if is_credit_purchase_request(lowered):
        return "credit_purchase"
    if is_credit_payment_request(lowered):
        return "credit_payment"
    if is_transfer_request(lowered):
        return "transfer"
    if is_deposit_request(lowered):
        return "deposit"
    if is_withdraw_request(lowered):
        return "withdraw"
    if is_balance_request(lowered):
        return "balance"

    intent_patterns = [
        ("loan_accept", ["accept loan", "take loan", "accept offer", "fund the loan", "get the loan", "proceed with loan", "open the loan"]),
        ("lost_card", ["lost", "stolen", "fraud", "unauthorized", "unauthorised", "suspicious", "charge i don't recognize", "not my charge", "card was taken"]),
        ("rewards_history", ["rewards history", "reward history", "points history", "cashback history"]),
        ("redeem_rewards", ["redeem", "cash out rewards", "convert rewards", "convert my rewards", "statement credit", "use my points", "use points", "cashback redemption"]),
        ("rewards_balance", ["rewards points", "reward points", "points balance", "cashback rewards", "cash back rewards", "rewards balance", "how many points", "how much cashback", "cashback balance"]),
        ("rewards_info", ["earn rewards", "cashback rate", "cash back rate", "bonus points", "reward categories", "extra rewards", "points for groceries", "points for restaurants"]),
        ("credit_payment", [
            "pay credit card", "credit card payment", "pay my card", "pay card", "make a card payment",
            "add money to my credit card", "add money to credit card", "add money to my rewards card", "add money to rewards card",
            "add money to my reward card", "add money to reward card", "pay toward my credit card",
            "pay off", "payoff", "pay in full", "pay full balance", "pay the full balance", "pay my full balance",
            "pay off my rewards", "pay off my reward", "pay off my credit", "pay off the rewards", "pay off the reward",
            "zero balance", "nothing owed", "nothing is owed", "balance is zero", "no balance owed"
        ]),
        ("credit_purchase", ["charge", "charged", "buy", "bought", "purchase", "purchased", "spend", "spent", "use my credit card", "used my credit card", "use rewards card", "used my rewards card", "swipe", "swiped"]),
        ("unfreeze_card", ["unfreeze", "unlock card", "unlock my card", "reactivate", "re activate", "turn on card", "turn on my card", "turn my card on", "enable card", "enable my card", "resume card"]),
        ("freeze_card", ["freeze", "lock card", "lock my card", "deactivate", "de activate", "turn off card", "turn off my card", "turn my card off", "disable card", "disable my card", "block card", "pause card", "pause my card", "cancel my card"]),
        ("activate_card", ["activate my new", "activate new", "activate card", "new card", "start using card"]),
        ("deposit", ["deposit", "add", "add $", "add money", "put", "put $", "put money", "put into", "top up", "add cash", "fund my account", "fund checking", "fund savings", "credit my account", "put cash", "load money", "load cash", "place money", "add funds"]),
        ("withdraw", ["withdraw", "take out", "cash out", "remove money", "atm", "pull out", "get cash", "take cash", "withdrawal", "deduct"]),
        ("transfer", ["transfer", "send money", "move money", "move $", "zelle", "venmo", "pay from", "move funds", "send funds", "shift money", "wire money", "move my checking", "move my savings", "checking to savings", "savings to checking", "checking into savings", "savings into checking", "from checking to savings", "from savings to checking"]),
        ("balance", ["balance", "balances", "current balance", "current balances", "current accounts", "account balance", "account balances", "show balances", "show my accounts", "all my accounts", "how much", "money do i have", "available", "account total", "account summary", "account overview", "funds", "what do i have", "how much is in", "check my account", "account amount", "credit limit", "available credit", "amount owed", "what do i owe"]),
        ("transactions", ["transaction", "history", "recent", "statement", "spending", "activity", "ledger", "purchases", "payments", "deposits", "withdrawals"]),
        ("routing", ["routing", "account number", "direct deposit", "wire", "ach", "sort code"]),
        ("fees", ["fee", "fees", "overdraft", "late fee", "maintenance charge", "monthly charge"]),
        ("bill_pay", ["pay bill", "bill pay", "pay my bill", "utility bill", "electric bill", "phone bill", "rent payment"]),
        ("dispute", ["dispute", "chargeback", "wrong charge", "double charged", "merchant dispute"]),
        ("travel_notice", ["travel notice", "traveling", "travelling", "international trip", "use my card abroad", "going abroad"]),
        ("checks", ["order checks", "cashier", "certified check", "stop payment", "checkbook"]),
        ("appointment", ["appointment", "branch", "banker", "meet with", "schedule"]),
        ("loan", ["loan", "borrow", "mortgage", "apr", "interest rate", "financing", "credit line", "prequalify", "pre qualify"]),
        ("help", ["help", "what can you do", "commands", "options", "examples", "features"]),
    ]

    candidates = {lowered, normalized_card_text}
    for intent, keywords in intent_patterns:
        if any(contains_phrase(candidate, keyword) for candidate in candidates for keyword in keywords):
            if intent == "credit_payment" and is_full_credit_payoff_request(lowered) and not references_rewards_credit_card(lowered):
                continue
            if intent == "credit_purchase" and "credit" not in lowered and "rewards" not in lowered and "reward" not in lowered and "card" not in lowered:
                continue
            return intent
    return "general"


# -----------------------------
# Formatting and banking actions
# -----------------------------

def format_money(amount: float) -> str:
    return f"${amount:,.2f}"


def credit_owed() -> float:
    return max(0.0, -st.session_state.accounts["credit"]["balance"])


def available_credit() -> float:
    credit_acct = st.session_state.accounts["credit"]
    return max(0.0, credit_acct["credit_limit"] - credit_owed())


def reward_cash_value() -> float:
    return round(st.session_state.rewards["points"] * st.session_state.rewards["point_value"], 2)


def get_balances() -> str:
    lines = ["Here are your current mock balances:"]
    total_cash = 0.0
    for key, acct in st.session_state.accounts.items():
        label = acct["name"]
        last4 = acct["last4"]
        if key == "credit":
            lines.append(
                f"- {label} ending in {last4}: {format_money(credit_owed())} owed, "
                f"available credit {format_money(available_credit())} of {format_money(acct['credit_limit'])}"
            )
        else:
            total_cash += acct["balance"]
            lines.append(f"- {label} ending in {last4}: {format_money(acct['balance'])}")
    lines.append(f"- Total cash across checking and savings: {format_money(total_cash)}")
    return "\n".join(lines)


def deposit(text: str) -> str:
    amount = money_from_text(text)
    account = account_from_text(text)
    if "debit card" in text.lower():
        account = "checking"
    if account == "credit":
        return credit_card_payment(text)
    if amount is None:
        if "debit card" in text.lower():
            return "Your debit card is linked to checking. How much would you like to add to checking? Try: `add $100 to my debit card`."
        return "How much would you like to deposit? Try: `deposit $100 into checking`."
    if amount <= 0:
        return "Deposit amount must be greater than $0."

    st.session_state.accounts[account]["balance"] += amount
    add_transaction("Deposit", account, amount, f"Mock deposit into {account}")
    debit_note = " because your debit card is linked to checking" if "debit card" in text.lower() else ""
    return (
        f"Done — I deposited **{format_money(amount)}** into your {account} account{debit_note}.\n\n"
        f"New {account} balance: **{format_money(st.session_state.accounts[account]['balance'])}**."
    )


def withdraw(text: str) -> str:
    amount = money_from_text(text)
    account = account_from_text(text)
    if amount is None:
        return "How much would you like to withdraw? Try: `withdraw $40 from checking`."
    if amount <= 0:
        return "Withdrawal amount must be greater than $0."
    if account == "credit":
        return "Withdrawals are only available from checking or savings in this demo. For the credit card, you can make payments or purchases."
    if st.session_state.accounts[account]["balance"] < amount:
        return f"I can’t complete that withdrawal because your {account} balance is **{format_money(st.session_state.accounts[account]['balance'])}**."

    st.session_state.accounts[account]["balance"] -= amount
    add_transaction("Withdrawal", account, -amount, f"Mock withdrawal from {account}")
    return (
        f"Done — I withdrew **{format_money(amount)}** from your {account} account.\n\n"
        f"New {account} balance: **{format_money(st.session_state.accounts[account]['balance'])}**."
    )


def transfer(text: str) -> str:
    amount = money_from_text(text)
    source, destination = transfer_accounts_from_text(text)

    if amount is None and should_transfer_full_balance(text):
        amount = st.session_state.accounts[source]["balance"]
    if amount is None:
        return "How much would you like to transfer? Try: `transfer $75 from checking to savings` or `move all from checking to savings`."
    if amount <= 0:
        return "Transfer amount must be greater than $0."
    if source == "credit" and destination != "credit":
        return "This demo does not allow transfers out of a credit card balance. You can make a credit-card payment from checking instead."
    if source != "credit" and st.session_state.accounts[source]["balance"] < amount:
        return f"I can’t complete that transfer because your {source} balance is **{format_money(st.session_state.accounts[source]['balance'])}**."

    st.session_state.accounts[source]["balance"] -= amount
    st.session_state.accounts[destination]["balance"] += amount
    add_transaction("Transfer Out", source, -amount, f"Transfer to {destination}")
    add_transaction("Transfer In", destination, amount, f"Transfer from {source}")
    return (
        f"Done — I transferred **{format_money(amount)}** from {source} to {destination}.\n\n"
        f"New {source} balance: **{format_money(st.session_state.accounts[source]['balance'])}**\n\n"
        f"New {destination} balance: **{format_money(st.session_state.accounts[destination]['balance'])}**"
    )


def credit_card_payment(text: str) -> str:
    lowered = text.lower()
    amount = money_from_text(text)
    source = "savings" if "savings" in lowered else "checking"
    owed = credit_owed()
    full_payoff = is_full_credit_payoff_request(text)

    if owed <= 0:
        return (
            "Your rewards credit card is already paid off. "
            f"Amount owed: **{format_money(0)}**. Available credit: **{format_money(available_credit())}**."
        )

    if amount is None and full_payoff:
        amount = owed
    elif amount is None:
        if "add money" in lowered and ("rewards" in lowered or "reward" in lowered or "credit" in lowered):
            return (
                f"A rewards credit card is paid down, not loaded with cash. Your current mock balance is **{format_money(owed)} owed**.\n\n"
                "To pay it off completely, type: `pay off my rewards card from checking`.\n"
                "To make a partial payment, type: `pay $100 to my rewards card from checking`."
            )
        return (
            f"Your current mock rewards credit-card balance is **{format_money(owed)} owed**.\n\n"
            "How much would you like to pay? Try: `pay $100 to my credit card from checking` or `pay off my rewards card`."
        )

    if amount <= 0:
        return "Credit-card payment amount must be greater than $0."
    if amount > owed:
        if full_payoff:
            amount = owed
        else:
            return (
                f"That payment is more than the current amount owed. Your rewards card balance is **{format_money(owed)}**.\n\n"
                "Try: `pay off my rewards card` to pay exactly the full balance."
            )
    if st.session_state.accounts[source]["balance"] < amount:
        return f"I can’t complete that payment because your {source} balance is **{format_money(st.session_state.accounts[source]['balance'])}**."

    st.session_state.accounts[source]["balance"] -= amount
    st.session_state.accounts["credit"]["balance"] += amount
    add_transaction("Credit Card Payment", source, -amount, f"Payment to rewards credit card from {source}")
    add_transaction("Credit Card Payment", "credit", amount, f"Payment received from {source}")

    if credit_owed() <= 0:
        st.session_state.accounts["credit"]["balance"] = 0.0
        return (
            f"Done — your rewards credit card has been paid in full. **{format_money(amount)}** was paid from {source}.\n\n"
            f"New {source} balance: **{format_money(st.session_state.accounts[source]['balance'])}**\n\n"
            f"Rewards card amount owed: **{format_money(0)}**. Available credit: **{format_money(available_credit())}**."
        )

    return (
        f"Done — I paid **{format_money(amount)}** toward your rewards credit card from {source}.\n\n"
        f"New {source} balance: **{format_money(st.session_state.accounts[source]['balance'])}**\n\n"
        f"Rewards card amount owed: **{format_money(credit_owed())}**. Available credit: **{format_money(available_credit())}**."
    )

def credit_card_purchase(text: str) -> str:
    amount = money_from_text(text)
    if amount is None:
        return "How much is the mock credit-card purchase? Try: `charge $100 in groceries on my rewards card`."
    if amount <= 0:
        return "Purchase amount must be greater than $0."
    if available_credit() < amount:
        return f"I can’t approve that mock purchase because your available credit is **{format_money(available_credit())}**."
    if st.session_state.cards["credit"]["status"] != "active":
        return "I can’t approve that mock purchase because your credit card is not active."

    category, multiplier = reward_category_from_text(text)
    points_earned = int(math.floor(amount * multiplier))
    st.session_state.accounts["credit"]["balance"] -= amount
    st.session_state.rewards["points"] += points_earned
    add_transaction("Credit Card Purchase", "credit", -amount, f"Mock {category} purchase")
    add_reward_history("Earned", points_earned, points_earned * st.session_state.rewards["point_value"], f"{multiplier}x points on {category}")
    return (
        f"Approved — I charged **{format_money(amount)}** to your rewards credit card for **{category}**.\n\n"
        f"You earned **{points_earned:,} points** at **{multiplier}x**.\n\n"
        f"Credit card amount owed: **{format_money(credit_owed())}**. Rewards balance: **{st.session_state.rewards['points']:,} points** "
        f"worth about **{format_money(reward_cash_value())}**."
    )


def show_transactions() -> str:
    txs = st.session_state.transactions[:7]
    if not txs:
        return "No mock transactions yet. Try depositing, withdrawing, transferring, paying a bill, or making a rewards-card purchase."
    lines = ["Here are your 7 most recent mock transactions:"]
    for tx in txs:
        sign = "+" if tx["amount"] >= 0 else ""
        lines.append(f"- {tx['timestamp']} — {tx['action']} on {tx['account']}: **{sign}{format_money(tx['amount'])}** ({tx['note']})")
    return "\n".join(lines)


def update_card_status(text: str, status: str) -> str:
    lowered = text.lower()
    card_type = "credit" if "credit" in lowered or "rewards" in lowered else "debit"
    st.session_state.cards[card_type]["status"] = status
    last4 = st.session_state.cards[card_type]["last4"]
    return f"Done — your {card_type} card ending in {last4} is now **{status}**."


def lost_card_response(text: str) -> str:
    card_type = "credit" if "credit" in text.lower() or "rewards" in text.lower() else "debit"
    st.session_state.cards[card_type]["status"] = "frozen"
    last4 = st.session_state.cards[card_type]["last4"]
    return (
        f"I froze your {card_type} card ending in {last4} to protect the account.\n\n"
        f"Next steps: review recent transactions, report unauthorized charges, and call mock support at **{MOCK_SUPPORT_NUMBER}**."
    )


# -----------------------------
# Rewards actions
# -----------------------------

def rewards_balance_response() -> str:
    points = st.session_state.rewards["points"]
    return (
        "Here is your mock rewards balance:\n\n"
        f"- Rewards points: **{points:,} points**\n"
        f"- Estimated cashback value: **{format_money(reward_cash_value())}**\n"
        "- Redemption rate: **100 points = $1.00**\n\n"
        "Try: `redeem $25 cashback`, `use all points for a statement credit`, or `convert rewards to cash`."
    )


def rewards_info_response() -> str:
    return (
        "Your mock rewards card earns:\n\n"
        "- **3x points** on groceries\n"
        "- **2x points** on restaurants, travel, and gas\n"
        "- **1x point** on everything else\n\n"
        "Examples you can test:\n"
        "- `charge $120 in groceries on my rewards card`\n"
        "- `redeem $25 cashback`\n"
        "- `show my rewards history`"
    )


def rewards_history_response() -> str:
    history = st.session_state.rewards["history"][:8]
    if not history:
        return "No rewards history yet. Try making a mock purchase with your rewards card."
    lines = ["Here is your recent mock rewards history:"]
    for item in history:
        sign = "+" if item["points"] >= 0 else ""
        lines.append(
            f"- {item['timestamp']} — {item['action']}: **{sign}{item['points']:,} points** "
            f"({item['note']}, value {format_money(item['value'])})"
        )
    return "\n".join(lines)


def points_requested_from_text(text: str) -> Optional[int]:
    lowered = text.lower().replace(",", "")
    point_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:points?|pts?)\b", lowered)
    if point_match:
        return int(float(point_match.group(1)))
    return None


def redeem_rewards(text: str) -> str:
    lowered = text.lower()
    available_points = int(st.session_state.rewards["points"])
    point_value = st.session_state.rewards["point_value"]
    available_value = reward_cash_value()

    if available_points <= 0:
        return "You do not have any rewards points available to redeem in this demo."

    points_requested = points_requested_from_text(text)
    amount_requested = money_from_text(text)

    if points_requested is not None:
        points_to_redeem = points_requested
        dollar_value = round(points_to_redeem * point_value, 2)
    elif amount_requested is not None:
        dollar_value = amount_requested
        points_to_redeem = int(math.ceil(dollar_value / point_value))
    elif any(phrase in lowered for phrase in ["all", "my rewards", "use my points", "convert rewards", "convert my rewards", "cash out"]):
        points_to_redeem = available_points
        dollar_value = available_value
    else:
        return rewards_balance_response()

    if points_to_redeem <= 0 or dollar_value <= 0:
        return "Redemption amount must be greater than zero."
    if points_to_redeem > available_points:
        return (
            f"You only have **{available_points:,} points** worth about **{format_money(available_value)}**. "
            "Try a smaller redemption amount."
        )

    redeem_to_cash = "cash" in lowered or "checking" in lowered or "bank account" in lowered
    st.session_state.rewards["points"] -= points_to_redeem

    if redeem_to_cash:
        st.session_state.accounts["checking"]["balance"] += dollar_value
        add_transaction("Rewards Cash Redemption", "checking", dollar_value, "Rewards converted to checking cash")
        add_reward_history("Redeemed", -points_to_redeem, -dollar_value, "Converted rewards to checking cash")
        return (
            f"Done — I converted **{points_to_redeem:,} points** into **{format_money(dollar_value)}** cash and added it to checking.\n\n"
            f"New checking balance: **{format_money(st.session_state.accounts['checking']['balance'])}**\n"
            f"Remaining rewards: **{st.session_state.rewards['points']:,} points**."
        )

    st.session_state.accounts["credit"]["balance"] += dollar_value
    add_transaction("Rewards Statement Credit", "credit", dollar_value, "Rewards redeemed as statement credit")
    add_reward_history("Redeemed", -points_to_redeem, -dollar_value, "Statement credit redemption")
    return (
        f"Done — I redeemed **{points_to_redeem:,} points** for a **{format_money(dollar_value)} statement credit**.\n\n"
        f"Credit card amount owed: **{format_money(credit_owed())}**\n"
        f"Remaining rewards: **{st.session_state.rewards['points']:,} points** worth about **{format_money(reward_cash_value())}**."
    )


# -----------------------------
# Loan inquiry logic
# -----------------------------

LOAN_RULES = {
    "personal": {"label": "Personal Loan", "min_credit": 580, "min_income": 20_000, "max_income_multiplier": 0.50, "max_amount": 50_000, "base_apr": 8.5},
    "auto": {"label": "Auto Loan", "min_credit": 600, "min_income": 25_000, "max_income_multiplier": 0.75, "max_amount": 90_000, "base_apr": 6.5},
    "student": {"label": "Student Loan", "min_credit": 300, "min_income": 0, "max_income_multiplier": 1.25, "max_amount": 100_000, "base_apr": 5.5},
    "business": {"label": "Business Loan", "min_credit": 640, "min_income": 50_000, "max_income_multiplier": 1.50, "max_amount": 250_000, "base_apr": 9.5},
    "mortgage": {"label": "Mortgage", "min_credit": 620, "min_income": 40_000, "max_income_multiplier": 4.00, "max_amount": 900_000, "base_apr": 5.8},
}


def detect_loan_type(text: str) -> Optional[str]:
    lowered = text.lower()
    if any(word in lowered for word in ["mortgage", "home loan", "house loan"]):
        return "mortgage"
    if any(word in lowered for word in ["auto", "car", "vehicle"]):
        return "auto"
    if "student" in lowered or "school" in lowered or "education" in lowered:
        return "student"
    if "business" in lowered or "startup" in lowered or "company" in lowered:
        return "business"
    if "personal" in lowered:
        return "personal"
    return None


def parse_credit_score(text: str) -> Optional[int]:
    lowered = text.lower()
    if "credit card" in lowered and "score" not in lowered:
        return None
    patterns = [
        r"(?:credit\s+score|score)\s*(?:is|of|:|around|about|estimated|estimate)?\s*(\d{1,3})\b",
        r"(?:credit\s+score|score)\s*(?:between|from)\s*(\d{1,3})\s*(?:and|to|-)\s*\d{1,3}",
        r"\b(\d{3})\s*(?:credit\s+score|score)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, lowered)
        if match:
            return int(match.group(1))
    return None


def parse_income_range(text: str) -> Tuple[Optional[float], Optional[float]]:
    lowered = text.lower().replace("$", "")
    if not any(word in lowered for word in ["income", "salary", "earn"]):
        return None, None
    start_match = re.search(r"(income|salary|earn(?:ing)?s?)", lowered)
    if not start_match:
        return None, None

    fragment = lowered[start_match.start(): start_match.start() + 100]
    stop_match = re.search(r"\b(credit\s+score|score)\b", fragment)
    if stop_match and stop_match.start() > 0:
        fragment = fragment[:stop_match.start()]

    money_pattern = r"\d+(?:\.\d+)?\s*(?:k|m|thousand|million|grand)?"
    values = [compact_money_from_text(v) for v in re.findall(money_pattern, fragment)]
    values = [v for v in values if v is not None]
    if len(values) >= 2:
        return min(values[0], values[1]), max(values[0], values[1])
    if len(values) == 1:
        return values[0], values[0]

    word_value = money_from_text(fragment)
    if word_value is not None:
        return word_value, word_value
    return None, None


def parse_loan_amount(text: str) -> Optional[float]:
    lowered = text.lower()
    amount_patterns = [
        r"(?:loan|borrow|borrowing|mortgage|financing)\s*(?:for|of|amount|worth|is|:)?\s*(\$?\s*\d[\d,]*(?:\.\d+)?\s*(?:k|m|thousand|million|grand|billion)?)",
        r"(?:for|of)\s*(\$?\s*\d[\d,]*(?:\.\d+)?\s*(?:k|m|thousand|million|grand|billion)?)\s*(?:loan|mortgage)?",
        r"(?:amount|borrow)\s*(?:is|:)?\s*(\$?\s*\d[\d,]*(?:\.\d+)?\s*(?:k|m|thousand|million|grand|billion)?)",
    ]
    for pattern in amount_patterns:
        match = re.search(pattern, lowered)
        if match:
            return compact_money_from_text(match.group(1))
    if not any(word in lowered for word in ["income", "salary", "earn", "credit score", "score"]):
        return money_from_text(lowered)
    return None


def update_loan_inquiry_from_text(text: str) -> None:
    inquiry = st.session_state.loan_inquiry
    inquiry["active"] = True

    loan_type = detect_loan_type(text)
    if loan_type:
        inquiry["loan_type"] = loan_type
    amount = parse_loan_amount(text)
    if amount is not None:
        inquiry["amount"] = amount
    income_low, income_high = parse_income_range(text)
    if income_low is not None:
        inquiry["income_low"] = income_low
        inquiry["income_high"] = income_high
    score = parse_credit_score(text)
    if score is not None:
        inquiry["credit_score"] = score


def describe_loan_inquiry() -> str:
    inquiry = st.session_state.loan_inquiry
    filled = []
    if inquiry.get("loan_type"):
        filled.append(f"loan type: **{LOAN_RULES[inquiry['loan_type']]['label']}**")
    if inquiry.get("amount") is not None:
        filled.append(f"amount: **{format_money(float(inquiry['amount']))}**")
    if inquiry.get("income_low") is not None:
        if inquiry.get("income_low") == inquiry.get("income_high"):
            filled.append(f"income: **{format_money(float(inquiry['income_low']))} per year**")
        else:
            filled.append(f"income range: **{format_money(float(inquiry['income_low']))}–{format_money(float(inquiry['income_high']))} per year**")
    if inquiry.get("credit_score") is not None:
        filled.append(f"credit score: **{inquiry['credit_score']}**")
    return "\n".join(f"- {item}" for item in filled) if filled else "none yet"


def missing_loan_fields() -> List[str]:
    inquiry = st.session_state.loan_inquiry
    missing = []
    if not inquiry.get("loan_type"):
        missing.append("loan type")
    if inquiry.get("amount") is None:
        missing.append("desired amount")
    if inquiry.get("income_low") is None:
        missing.append("income range or yearly income")
    if inquiry.get("credit_score") is None:
        missing.append("credit score range or estimated score")
    return missing


def evaluate_mock_loan() -> str:
    inquiry = st.session_state.loan_inquiry
    loan_type = str(inquiry["loan_type"])
    amount = float(inquiry["amount"])
    income_low = float(inquiry["income_low"])
    income_high = float(inquiry["income_high"])
    credit_score = int(inquiry["credit_score"])
    rule = LOAN_RULES[loan_type]
    income_mid = (income_low + income_high) / 2
    st.session_state.loan_offer = None

    if credit_score < 300 or credit_score > 850:
        return f"I can’t evaluate that mock application because the credit score looks invalid. Credit scores in this demo must be between **300 and 850**. You entered **{credit_score}**."
    if amount <= 0:
        return "I can’t evaluate that mock application because the loan amount must be greater than $0."
    if income_mid < 0:
        return "I can’t evaluate that mock application because income cannot be negative."

    reasons = []
    if credit_score < rule["min_credit"]:
        reasons.append(f"credit score is too low for a {rule['label']} in this demo (minimum: {rule['min_credit']}, entered: {credit_score})")
    if income_mid < rule["min_income"]:
        reasons.append(f"income is below the mock minimum for this loan type (minimum: {format_money(rule['min_income'])}/year, entered midpoint: {format_money(income_mid)}/year)")
    if amount > rule["max_amount"]:
        reasons.append(f"requested amount is above the demo cap for this loan type (cap: {format_money(rule['max_amount'])}, requested: {format_money(amount)})")
    if income_mid > 0 and amount > income_mid * rule["max_income_multiplier"]:
        reasons.append(f"requested amount is too high compared with income in this demo (max mock amount based on income: {format_money(income_mid * rule['max_income_multiplier'])})")

    summary = (
        f"Mock loan review for **{rule['label']}**:\n\n"
        f"- Requested amount: **{format_money(amount)}**\n"
        f"- Income used for review: **{format_money(income_mid)}/year**\n"
        f"- Credit score: **{credit_score}**\n"
    )

    if reasons:
        return summary + "\n**Mock decision: Declined / not eligible right now.**\n\nReason(s):\n" + "\n".join(f"- {reason}" for reason in reasons) + "\n\nThis is only a demo rule check, not a real lending decision."

    apr = rule["base_apr"] + max(0, 760 - credit_score) / 45
    if loan_type == "student":
        apr = max(3.0, apr - 1.0)
    monthly_payment = amount * (1 + apr / 100) / 36
    st.session_state.loan_offer = {
        "id": str(uuid.uuid4())[:8],
        "loan_type": loan_type,
        "label": rule["label"],
        "amount": amount,
        "apr": round(apr, 2),
        "term_months": 36,
        "monthly_payment": round(monthly_payment, 2),
    }

    return (
        summary
        + "\n**Mock decision: Pre-qualified.**\n\n"
        + f"Demo offer: **{format_money(amount)}** at about **{apr:.2f}% APR** for **36 months**.\n"
        + f"Estimated mock monthly payment: **{format_money(monthly_payment)}**.\n\n"
        + "To continue, type **`accept loan offer`** or use the Loans panel. This does not run real credit checks or approve a real loan."
    )


def mock_loan_response(text: str) -> str:
    update_loan_inquiry_from_text(text)
    missing = missing_loan_fields()
    if missing:
        return (
            "I can start a mock loan inquiry. This demo does not run real credit checks.\n\n"
            "What I have so far:\n\n"
            f"{describe_loan_inquiry()}\n\n"
            f"Still needed: {', '.join(missing)}.\n\n"
            "Example: `personal loan for $10,000, income 50k to 70k, credit score 720`."
        )
    return evaluate_mock_loan()


def accept_loan_offer() -> str:
    offer = st.session_state.loan_offer
    if not offer:
        return "There is no active mock loan offer to accept. First pre-qualify with something like: `personal loan for $10,000, income 50k to 70k, credit score 720`."

    loan_record = {
        "id": offer["id"],
        "loan_type": offer["loan_type"],
        "label": offer["label"],
        "principal": offer["amount"],
        "remaining_balance": offer["amount"],
        "apr": offer["apr"],
        "term_months": offer["term_months"],
        "monthly_payment": offer["monthly_payment"],
        "opened": now_stamp(),
    }
    st.session_state.active_loans.insert(0, loan_record)
    st.session_state.accounts["checking"]["balance"] += offer["amount"]
    add_transaction("Loan Disbursement", "checking", offer["amount"], f"Mock {offer['label']} funds deposited")
    st.session_state.loan_offer = None
    st.session_state.loan_inquiry = empty_loan_inquiry()
    return (
        f"Done — I opened the mock **{loan_record['label']}** and deposited **{format_money(loan_record['principal'])}** into checking.\n\n"
        f"APR: **{loan_record['apr']:.2f}%** | Term: **{loan_record['term_months']} months** | Estimated payment: **{format_money(loan_record['monthly_payment'])}/month**\n\n"
        f"New checking balance: **{format_money(st.session_state.accounts['checking']['balance'])}**."
    )


# -----------------------------
# Broader banking responses
# -----------------------------

def routing_response() -> str:
    checking_last4 = st.session_state.accounts["checking"]["last4"]
    return (
        "For direct deposit or ACH transfers in this mock bank:\n\n"
        f"- Routing number: **{ROUTING_NUMBER}**\n"
        f"- Checking account ending: **{checking_last4}**\n\n"
        "For security, the full account number is hidden in this demo."
    )


def bill_pay_response(text: str) -> str:
    amount = money_from_text(text)
    if amount is None:
        return "I can make a mock bill payment from checking. How much is the bill? Try: `pay my electric bill $85`."
    if amount <= 0:
        return "Bill payment amount must be greater than $0."
    if st.session_state.accounts["checking"]["balance"] < amount:
        return f"I can’t pay that bill because your checking balance is **{format_money(st.session_state.accounts['checking']['balance'])}**."
    payee = "bill"
    if "electric" in text.lower():
        payee = "electric bill"
    elif "phone" in text.lower():
        payee = "phone bill"
    elif "rent" in text.lower():
        payee = "rent"
    st.session_state.accounts["checking"]["balance"] -= amount
    add_transaction("Bill Payment", "checking", -amount, f"Mock payment to {payee}")
    return f"Done — I paid **{format_money(amount)}** toward your mock {payee} from checking. New checking balance: **{format_money(st.session_state.accounts['checking']['balance'])}**."


def dispute_response() -> str:
    return (
        "I can start a mock dispute case. Please provide the merchant name, charge amount, and date.\n\n"
        "Example: `dispute a $42.19 charge from Coffee Shop on June 1`.\n\n"
        "For this demo, I do not contact a real bank or merchant."
    )


def travel_notice_response() -> str:
    return (
        "I added a mock travel-note workflow. Tell me the destination and travel dates.\n\n"
        "Example: `I am traveling to Italy July 3 to July 12`.\n\n"
        "In a real app, this would update card monitoring rules."
    )


def checks_response() -> str:
    return (
        "I can help with mock check services:\n\n"
        "- order a checkbook\n"
        "- request a cashier’s check\n"
        "- place a stop payment\n\n"
        "Example: `order checks for my checking account`."
    )


def appointment_response() -> str:
    return (
        "I can schedule a mock banker appointment. Tell me the topic and preferred day/time.\n\n"
        "Example: `schedule an appointment about a mortgage tomorrow afternoon`."
    )


def help_response() -> str:
    return (
        "You can test the banking assistant with prompts like:\n\n"
        "**Accounts:** `what are my current balances`, `show my account summary`, `deposit $100 into checking`, `withdraw $40 from savings`, `transfer $75 from checking to savings`\n\n"
        "**Cards:** `freeze my card`, `deactivate my rewards card`, `pay $100 to my credit card`, `pay off my rewards card`, `pay my rewards card in full`, `charge $120 in groceries on my rewards card`\n\n"
        "**Rewards:** `show my rewards points`, `redeem $25 cashback`, `use all points for a statement credit`, `convert rewards to cash`, `show rewards history`\n\n"
        "**Loans:** `personal loan for $10,000, income 50k to 70k, credit score 720`, then `accept loan offer`\n\n"
        "**Other banking:** `pay my electric bill $85`, `what is my routing number`, `dispute a charge`, `set a travel notice`, `order checks`."
    )


def answer_general_banking(intent: str) -> str:
    responses = {
        "fees": "In this mock bank, standard checking has no monthly maintenance fee. Overdrafts are declined by default, so no overdraft fee is charged in the demo. Credit-card late fees are not simulated.",
        "loan": "I can start a mock loan inquiry. Tell me the loan type, desired amount, income range, and credit score. Example: `personal loan for $10,000, income 50k to 70k, credit score 720`.",
        "general": "I can help with accounts, deposits, withdrawals, transfers, card status, credit-card payments, rewards points, reward redemption, mock loans, bill pay, routing info, disputes, travel notices, and appointments. Try: `help`.",
    }
    return responses.get(intent, responses["general"])


def continuing_loan_context(text: str) -> bool:
    if not st.session_state.loan_inquiry.get("active"):
        return False
    lowered = text.lower()
    return any(keyword in lowered for keyword in ["income", "salary", "credit score", "score", "loan", "borrow", "mortgage", "personal", "auto", "car", "student", "business"])


def chatbot_reply(text: str) -> str:
    intent = detect_intent(text)
    st.session_state.last_intent = intent
    st.session_state.last_prompt = text
    if intent == "loan_accept":
        return accept_loan_offer()
    if intent == "loan" or continuing_loan_context(text):
        return mock_loan_response(text)
    if intent == "rewards_balance":
        return rewards_balance_response()
    if intent == "redeem_rewards":
        return redeem_rewards(text)
    if intent == "rewards_history":
        return rewards_history_response()
    if intent == "rewards_info":
        return rewards_info_response()
    if intent == "credit_payment":
        return credit_card_payment(text)
    if intent == "credit_purchase":
        return credit_card_purchase(text)
    if intent == "balance":
        return get_balances()
    if intent == "deposit":
        return deposit(text)
    if intent == "withdraw":
        return withdraw(text)
    if intent == "transfer":
        return transfer(text)
    if intent == "transactions":
        return show_transactions()
    if intent == "freeze_card":
        return update_card_status(text, "frozen")
    if intent == "unfreeze_card":
        return update_card_status(text, "active")
    if intent == "activate_card":
        return update_card_status(text, "active")
    if intent == "lost_card":
        return lost_card_response(text)
    if intent == "routing":
        return routing_response()
    if intent == "bill_pay":
        return bill_pay_response(text)
    if intent == "dispute":
        return dispute_response()
    if intent == "travel_notice":
        return travel_notice_response()
    if intent == "checks":
        return checks_response()
    if intent == "appointment":
        return appointment_response()
    if intent == "help":
        return help_response()
    if intent == "general":
        return smart_general_response(text)
    return answer_general_banking(intent)


# -----------------------------
# Streamlit UI
# -----------------------------

st.set_page_config(page_title="Banking Chatbot", page_icon="🏦", layout="wide")
initialize_state()

st.title("🏦 Banking Chatbot")
st.caption("A mock banking assistant with accounts, cards, rewards, loan pre-qualification, bill pay, and chat automation.")

st.markdown(
    """
    <style>
    div[data-testid="stVerticalBlock"]:has(.ledger-intent-panel) {
        position: sticky;
        top: 0.75rem;
        align-self: flex-start;
    }
    .small-muted {
        color: #6b7280;
        font-size: 0.9rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_scrollable_chat() -> None:
    """Render chat history inside a real fixed-height scrollable HTML pane."""
    message_blocks = []
    for message in st.session_state.messages:
        role = message.get("role", "assistant")
        is_user = role == "user"
        label = "You" if is_user else "Bank Bot"
        raw_content = message.get("content", "")
        if not is_user:
            raw_content = clean_bot_response(raw_content)
        safe_content = html.escape(str(raw_content)).replace("\n", "<br>")
        bubble_bg = "#e8f1ff" if is_user else "#f3f4f6"
        border = "#bfdbfe" if is_user else "#e5e7eb"
        align = "margin-left:auto;" if is_user else "margin-right:auto;"
        message_blocks.append(
            f"""
            <div class=\"chat-row\">
                <div class=\"chat-bubble\" style=\"background:{bubble_bg}; border-color:{border}; {align}\">
                    <div class=\"chat-label\">{label}</div>
                    <div class=\"chat-content\">{safe_content}</div>
                </div>
            </div>
            """
        )

    chat_html = f"""
    <!doctype html>
    <html>
    <head>
        <style>
            html, body {{
                margin: 0;
                padding: 0;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
                background: transparent;
            }}
            .chat-shell {{
                height: 355px;
                overflow-y: auto;
                overflow-x: hidden;
                border: 1px solid #d1d5db;
                border-radius: 12px;
                padding: 12px;
                background: #ffffff;
                box-sizing: border-box;
            }}
            .chat-row {{
                width: 100%;
                display: flex;
                margin-bottom: 10px;
            }}
            .chat-bubble {{
                max-width: 82%;
                border: 1px solid;
                border-radius: 13px;
                padding: 9px 11px;
                color: #111827;
                box-sizing: border-box;
                word-wrap: break-word;
                overflow-wrap: anywhere;
                line-height: 1.35;
            }}
            .chat-label {{
                font-size: 0.74rem;
                font-weight: 700;
                color: #4b5563;
                margin-bottom: 4px;
            }}
            .chat-content {{
                font-size: 0.94rem;
                white-space: normal;
            }}
        </style>
    </head>
    <body>
        <div id=\"chat-shell\" class=\"chat-shell\">
            {''.join(message_blocks)}
        </div>
        <script>
            const chat = document.getElementById('chat-shell');
            chat.scrollTop = chat.scrollHeight;
        </script>
    </body>
    </html>
    """
    components.html(chat_html, height=370, scrolling=False)

with st.sidebar:
    st.header("Mock Bank Dashboard")
    if st.button("Reset demo data"):
        reset_demo()
        st.rerun()

    st.divider()
    st.subheader("Accounts")
    for key, acct in st.session_state.accounts.items():
        if key == "credit":
            st.metric(
                label=f"{acct['name']} ••••{acct['last4']}",
                value=f"{format_money(credit_owed())} owed",
                delta=f"Avail. {format_money(available_credit())}",
            )
        else:
            st.metric(
                label=f"{acct['name']} ••••{acct['last4']}",
                value=format_money(acct["balance"]),
                delta=f"{acct['interest_rate']}% APY" if acct["interest_rate"] else None,
            )

    st.subheader("Cards")
    for card_type, card in st.session_state.cards.items():
        st.write(f"**{card_type.title()} card ••••{card['last4']}** — `{card['status']}`")

    st.subheader("Rewards")
    st.metric("Points", f"{st.session_state.rewards['points']:,}", f"≈ {format_money(reward_cash_value())}")

    if st.session_state.loan_offer:
        st.subheader("Pending Loan Offer")
        offer = st.session_state.loan_offer
        st.write(f"**{offer['label']}** — {format_money(offer['amount'])}")
        st.write(f"APR `{offer['apr']:.2f}%` | Payment `{format_money(offer['monthly_payment'])}/mo`")
        if st.button("Accept loan offer"):
            reply = accept_loan_offer()
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()

main_tab, actions_tab, rewards_tab, loans_tab, guide_tab = st.tabs(["Chat", "Quick Actions", "Rewards Card", "Loans", "Example Prompts"])

with main_tab:
    chat_col, data_col = st.columns([1.2, 1])
    with chat_col:
        st.subheader("Chat")
        st.caption("Chat history is a fixed-height scroll box; scroll inside it to review older messages.")
        render_scrollable_chat()

        user_input = st.chat_input("Ask a banking question or request an action...")
        if user_input:
            st.session_state.messages.append({"role": "user", "content": user_input})
            response = clean_bot_response(chatbot_reply(user_input))
            st.session_state.messages.append({"role": "assistant", "content": response})
            st.rerun()

    with data_col:
        st.markdown('<span class="ledger-intent-panel"></span>', unsafe_allow_html=True)
        st.subheader("Transaction Ledger")
        if st.session_state.transactions:
            df = pd.DataFrame(st.session_state.transactions)
            st.dataframe(df, use_container_width=True, hide_index=True, height=330)
        else:
            st.info("No transactions yet. Use the chat or quick action panel to create one.")

        st.subheader("Intent Classification")
        st.write("Last detected intent:", f"`{st.session_state.last_intent}`")
        st.caption(f"Last prompt: {st.session_state.last_prompt}")
        sample = st.text_input("Test another prompt", value="show my rewards points")
        st.write("Detected intent:", f"`{detect_intent(sample)}`")

with actions_tab:
    st.subheader("Quick Banking Actions")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("### Deposit / Withdraw")
        dw_action = st.selectbox("Action", ["Deposit", "Withdraw"], key="dw_action")
        dw_account = st.selectbox("Account", ["checking", "savings"], key="dw_account")
        dw_amount = st.number_input("Amount", min_value=0.0, step=10.0, format="%.2f", key="dw_amount")
        if st.button("Run deposit/withdraw"):
            reply = deposit(f"deposit ${dw_amount} into {dw_account}") if dw_action == "Deposit" else withdraw(f"withdraw ${dw_amount} from {dw_account}")
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()
    with col2:
        st.markdown("### Transfer")
        from_account = st.selectbox("From", ["checking", "savings"], key="transfer_from")
        to_account = st.selectbox("To", ["savings", "checking"], key="transfer_to")
        transfer_amount = st.number_input("Transfer amount", min_value=0.0, step=10.0, format="%.2f", key="transfer_amount")
        if st.button("Run transfer"):
            reply = transfer(f"transfer ${transfer_amount} from {from_account} to {to_account}")
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()
    with col3:
        st.markdown("### Credit Card / Bills")
        card_payment = st.number_input("Card payment", min_value=0.0, step=10.0, format="%.2f", key="card_payment")
        if st.button("Pay credit card"):
            reply = credit_card_payment(f"pay ${card_payment} to my credit card from checking")
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()
        if st.button("Pay rewards card in full"):
            reply = credit_card_payment("pay off my rewards card from checking")
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()
        bill_amount = st.number_input("Bill amount", min_value=0.0, step=10.0, format="%.2f", key="bill_amount")
        if st.button("Pay mock bill"):
            reply = bill_pay_response(f"pay bill ${bill_amount}")
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()

with rewards_tab:
    st.subheader("Rewards Credit Card")
    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Rewards Points", f"{st.session_state.rewards['points']:,}")
    r2.metric("Cashback Value", format_money(reward_cash_value()))
    r3.metric("Amount Owed", format_money(credit_owed()))
    r4.metric("Available Credit", format_money(available_credit()))

    st.markdown("### Mock Purchase to Earn Points")
    purchase_col1, purchase_col2, purchase_col3 = st.columns(3)
    purchase_amount = purchase_col1.number_input("Purchase amount", min_value=0.0, step=10.0, format="%.2f", key="purchase_amount")
    purchase_category = purchase_col2.selectbox("Category", ["groceries", "restaurants", "travel", "gas", "other"], key="purchase_category")
    if purchase_col3.button("Charge rewards card"):
        reply = credit_card_purchase(f"charge ${purchase_amount} in {purchase_category} on my rewards card")
        st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
        st.rerun()

    st.markdown("### Pay Rewards Card")
    payoff_col1, payoff_col2 = st.columns(2)
    payoff_col1.info(f"Current amount owed: {format_money(credit_owed())}")
    if payoff_col2.button("Pay full rewards-card balance from checking"):
        reply = credit_card_payment("pay off my rewards card from checking")
        st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
        st.rerun()

    st.markdown("### Redeem Rewards")
    redeem_col1, redeem_col2, redeem_col3 = st.columns(3)
    redeem_amount = redeem_col1.number_input("Cashback dollars to redeem", min_value=0.0, step=5.0, format="%.2f", key="redeem_amount")
    redeem_destination = redeem_col2.selectbox("Redeem to", ["statement credit", "checking cash"], key="redeem_destination")
    if redeem_col3.button("Redeem rewards"):
        if redeem_destination == "statement credit":
            reply = redeem_rewards(f"redeem ${redeem_amount} cashback as statement credit")
        else:
            reply = redeem_rewards(f"convert ${redeem_amount} rewards to checking cash")
        st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
        st.rerun()

    st.markdown("### Rewards History")
    rewards_df = pd.DataFrame(st.session_state.rewards["history"])
    st.dataframe(rewards_df, use_container_width=True, hide_index=True)

with loans_tab:
    st.subheader("Mock Loan Pre-Qualification")
    loan_col1, loan_col2 = st.columns(2)
    with loan_col1:
        loan_type = st.selectbox("Loan type", list(LOAN_RULES.keys()), format_func=lambda x: LOAN_RULES[x]["label"])
        loan_amount = st.number_input("Desired loan amount", min_value=0.0, step=1000.0, format="%.2f")
        income = st.number_input("Yearly income", min_value=0.0, step=1000.0, format="%.2f")
        score = st.number_input("Credit score", min_value=0, max_value=900, value=720, step=1)
        if st.button("Run mock pre-qualification"):
            reply = mock_loan_response(f"{loan_type} loan for ${loan_amount}, income {income}, credit score {score}")
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()
        if st.session_state.loan_offer and st.button("Accept current loan offer", key="accept_current_loan_offer_tab"):
            reply = accept_loan_offer()
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()

    with loan_col2:
        st.markdown("### Loan Rules in This Demo")
        rules_df = pd.DataFrame([
            {
                "Loan": value["label"],
                "Min Credit": value["min_credit"],
                "Min Income": format_money(value["min_income"]),
                "Max Amount": format_money(value["max_amount"]),
                "Income Multiplier": f"{value['max_income_multiplier']}x",
            }
            for value in LOAN_RULES.values()
        ])
        st.dataframe(rules_df, use_container_width=True, hide_index=True)
        st.markdown("### Active Mock Loans")
        if st.session_state.active_loans:
            loans_df = pd.DataFrame(st.session_state.active_loans)
            st.dataframe(loans_df, use_container_width=True, hide_index=True)
        else:
            st.info("No active mock loans yet. Pre-qualify, then accept an offer.")

with guide_tab:
    st.subheader("Example Prompts")
    st.markdown(
        """
**Rewards**
- `Show my rewards points.`
- `How many cashback rewards do I have?`
- `Redeem my rewards.`
- `Redeem $25 cashback.`
- `Use my points for a statement credit.`
- `Convert my rewards to cash.`
- `Show my rewards history.`
- `Charge $120 in groceries on my rewards card.`
- `I spent $500 on groceries on my rewards card.`

**Loans**
- `Can I apply for a loan?`
- `personal loan for $10,000, income 50k to 70k, credit score 720`
- `personal loan for $10,000, income 50k to 70k, credit score 0`
- `mortgage for $400,000, income 120k, credit score 720`
- `accept loan offer`

**Accounts and cards**
- `Can I add money to my debit card?`
- `Can I add money to my credit card?`
- `Pay $100 to my credit card from checking.`
- `Pay off my rewards credit card.`
- `Pay my rewards card in full.`
- `Make a payment so my rewards card balance is zero.`
- `Move all from checking to savings.`
- `Deactivate my rewards card.`

**Broader bank tasks**
- `Pay my electric bill $85.`
- `Set a travel notice.`
- `Dispute a charge.`
- `Order checks.`
- `Schedule a banker appointment.`
"""
    )

st.warning("Demo only: this app uses mock accounts stored in Streamlit session state. It does not connect to real banks or process real transactions.")
