"""Keyword-based demo intent detection."""
from __future__ import annotations

import re

from banking.parsing.requests import (
    is_balance_request,
    is_credit_payment_request,
    is_credit_purchase_request,
    is_deposit_request,
    is_full_credit_payoff_request,
    is_transfer_request,
    is_withdraw_request,
)
from banking.parsing.text import contains_phrase, references_rewards_credit_card

def detect_demo_intent(text: str) -> str:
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
        ("deposit", ["deposit", "add money", "add cash", "fund my account", "fund checking", "fund savings", "credit my account", "load money", "load cash", "place money", "add funds"]),
        ("withdraw", ["withdraw", "take out", "cash out", "remove money", "atm", "pull out", "get cash", "take cash", "withdrawal", "deduct"]),
        ("transfer", [
            "transfer", "send money", "move money", "move $", "zelle", "venmo", "pay from",
            "move funds", "send funds", "shift money", "wire money", "move my checking",
            "move my savings", "checking to savings", "savings to checking", "checking into savings",
            "savings into checking", "from checking to savings", "from savings to checking",
            "move to savings", "move to checking", "send to savings", "send to checking",
            "put from checking", "shift from checking", "transfer to savings", "transfer to checking",
        ]),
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

