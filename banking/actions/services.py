"""General banking service responses."""
from __future__ import annotations

import streamlit as st

from banking.actions.accounts import format_money
from banking.constants import ROUTING_NUMBER
from banking.parsing.text import money_from_text
from banking.session import add_transaction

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

