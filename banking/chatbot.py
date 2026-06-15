"""Main chatbot reply orchestration."""
from __future__ import annotations

from typing import Optional

import streamlit as st

from banking.actions.accounts import (
    credit_card_payment,
    credit_card_purchase,
    deposit,
    get_balances,
    lost_card_response,
    show_transactions,
    transfer,
    update_card_status,
    withdraw,
)
from banking.actions.loans import accept_loan_offer, mock_loan_response
from banking.actions.rewards import (
    redeem_rewards,
    rewards_balance_response,
    rewards_history_response,
    rewards_info_response,
)
from banking.actions.services import (
    answer_general_banking,
    appointment_response,
    bill_pay_response,
    checks_response,
    continuing_loan_context,
    dispute_response,
    help_response,
    routing_response,
    travel_notice_response,
)
from banking.intent.banking77_actions import BANKING77_DEMO_HANDLERS
from banking.intent.classifier import ClassificationResult, is_vague_message
from banking.intent.responses import banking77_info_response, vague_clarification_response
from banking.intent.router import detect_intent, reply_for_banking77_intent
from banking.parsing.text import money_from_text

def smart_general_response(text: str, classification: Optional[ClassificationResult] = None) -> str:
    """Useful fallback that still tries to help when the message is vague."""
    lowered = text.lower().strip()
    if lowered in {"hi", "hello", "hey", "yo", "thanks", "thank you", "bye", "goodbye"}:
        return (
            "Hi — I can help with mock banking tasks across 77 Banking77-style topics: balances, deposits, "
            "withdrawals, transfers, cards, top-ups, refunds, identity verification, and more. "
            "Try: `what are my current balances`, `my virtual card won't work`, or `cancel my pending transfer`."
        )
    if money_from_text(lowered) is not None:
        return (
            "I found an amount in your message. Use it with an action like: "
            "`deposit $300,000 into checking`, `transfer $300 from checking to savings`, "
            "`withdraw $50 from savings`, or `pay $100 to my rewards card`."
        )
    if classification and classification.confidence >= 0.2:
        if is_vague_message(text):
            return vague_clarification_response(classification, text)
        return banking77_info_response(classification.intent)
    return clarification_response(text)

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


def chatbot_reply(text: str) -> str:
    intent = detect_intent(text)
    st.session_state.last_intent = intent
    st.session_state.last_prompt = text
    classification = st.session_state.get("last_classification")
    action_text = st.session_state.get("last_normalized_prompt", text)

    if intent.startswith("banking77:"):
        banking77_label = intent.split(":", 1)[1]
        return reply_for_banking77_intent(banking77_label, text)

    if intent in BANKING77_DEMO_HANDLERS:
        return BANKING77_DEMO_HANDLERS[intent](action_text)

    if intent == "loan_accept":
        return accept_loan_offer()
    if intent == "loan" or continuing_loan_context(action_text):
        return mock_loan_response(action_text)
    if intent == "rewards_balance":
        return rewards_balance_response()
    if intent == "redeem_rewards":
        return redeem_rewards(action_text)
    if intent == "rewards_history":
        return rewards_history_response()
    if intent == "rewards_info":
        return rewards_info_response()
    if intent == "credit_payment":
        return credit_card_payment(action_text)
    if intent == "credit_purchase":
        return credit_card_purchase(action_text)
    if intent == "balance":
        return get_balances()
    if intent == "deposit":
        return deposit(action_text)
    if intent == "withdraw":
        return withdraw(action_text)
    if intent == "transfer":
        return transfer(action_text)
    if intent == "transactions":
        return show_transactions()
    if intent == "freeze_card":
        return update_card_status(action_text, "frozen")
    if intent == "unfreeze_card":
        return update_card_status(action_text, "active")
    if intent == "activate_card":
        return update_card_status(action_text, "active")
    if intent == "lost_card":
        return lost_card_response(action_text)
    if intent == "routing":
        return routing_response()
    if intent == "bill_pay":
        return bill_pay_response(action_text)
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
        return smart_general_response(text, classification)
    return answer_general_banking(intent)

