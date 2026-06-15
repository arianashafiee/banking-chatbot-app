"""Mock loan pre-qualification."""
from __future__ import annotations

import re
import uuid
from typing import List, Optional, Tuple

import streamlit as st

from banking.formatting import format_money
from banking.constants import LOAN_RULES
from banking.parsing.text import compact_money_from_text, money_from_text
from banking.session import add_transaction, empty_loan_inquiry, now_stamp

__all__ = [
    "LOAN_RULES",
    "accept_loan_offer",
    "continuing_loan_context",
    "mock_loan_response",
]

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

