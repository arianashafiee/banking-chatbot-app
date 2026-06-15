"""Streamlit session state helpers."""
from __future__ import annotations

import uuid
from dataclasses import asdict
from datetime import datetime
from typing import Dict, Optional

import streamlit as st

from banking.models import DEFAULT_ACCOUNTS, DEFAULT_CARDS, DEFAULT_REWARDS, Transaction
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
                    "Hi! I'm your mock banking assistant powered by Banking77 intent classification "
                    "(77 categories). I can manage checking, savings, cards, rewards, transfers, top-ups, "
                    "refunds, identity checks, loan inquiries, and more—even if your message is brief or vague."
                ),
            }
        ]
    if "loan_inquiry" not in st.session_state:
        st.session_state.loan_inquiry = empty_loan_inquiry()
    if "last_intent" not in st.session_state:
        st.session_state.last_intent = "none yet"
    if "last_prompt" not in st.session_state:
        st.session_state.last_prompt = "none yet"
    if "banking77_intent" not in st.session_state:
        st.session_state.banking77_intent = "none yet"
    if "banking77_confidence" not in st.session_state:
        st.session_state.banking77_confidence = 0.0
    if "banking77_alternatives" not in st.session_state:
        st.session_state.banking77_alternatives = []
    if "last_classification" not in st.session_state:
        st.session_state.last_classification = None
    if "last_normalized_prompt" not in st.session_state:
        st.session_state.last_normalized_prompt = "none yet"
    if "message_was_expanded" not in st.session_state:
        st.session_state.message_was_expanded = False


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
        "banking77_intent",
        "banking77_confidence",
        "banking77_alternatives",
        "last_classification",
        "last_normalized_prompt",
        "message_was_expanded",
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

