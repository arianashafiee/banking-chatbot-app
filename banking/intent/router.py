"""Hybrid intent routing."""
from __future__ import annotations

from typing import Optional, Tuple

import streamlit as st

from banking.intent.banking77_actions import BANKING77_DEMO_HANDLERS
from banking.intent.classifier import classify_banking77, is_vague_message
from banking.intent.demo_rules import detect_demo_intent
from banking.intent.responses import banking77_info_response, vague_clarification_response
from banking.parsing.normalize import prepare_user_message
from banking.parsing.requests import has_account_transfer_route, is_transfer_request


def get_conversation_context() -> Optional[str]:
    """Use the most recent user message to disambiguate vague follow-ups."""
    messages = st.session_state.get("messages", [])
    for message in reversed(messages):
        if message.get("role") == "user":
            return str(message.get("content", ""))
    return None


def prepare_message(text: str) -> Tuple[str, str, bool]:
    """Normalize and optionally expand a user message before routing."""
    context = get_conversation_context()
    if context and context.strip().lower() == text.strip().lower():
        context = None
    _, normalized, was_expanded = prepare_user_message(text, context=context)
    st.session_state.last_normalized_prompt = normalized
    st.session_state.message_was_expanded = was_expanded
    return text, normalized, was_expanded


def detect_intent(text: str) -> str:
    """Hybrid intent detection: demo action rules first, then Banking77 ML classifier."""
    raw, normalized, was_expanded = prepare_message(text)

    classification = classify_banking77(normalized, context=None)
    classification.used_context = was_expanded
    st.session_state.last_classification = classification
    st.session_state.banking77_intent = classification.intent
    st.session_state.banking77_confidence = classification.confidence
    st.session_state.banking77_alternatives = classification.alternatives

    demo_intent = detect_demo_intent(normalized)
    if demo_intent != "general":
        return demo_intent

    # Banking77 often labels internal moves as transfer_into_account / receiving_money.
    if has_account_transfer_route(normalized) or is_transfer_request(normalized):
        return "transfer"

    if classification.demo_action:
        if classification.demo_action == "balance" and (
            has_account_transfer_route(normalized) or is_transfer_request(normalized)
        ):
            return "transfer"
        return classification.demo_action

    if classification.confidence >= 0.22:
        if classification.intent in {"transfer_into_account", "receiving_money", "pending_transfer"}:
            if is_transfer_request(normalized) or has_account_transfer_route(normalized):
                return "transfer"
        return f"banking77:{classification.intent}"

    return "general"


def reply_for_banking77_intent(intent: str, text: str) -> str:
    _, normalized, _ = prepare_message(text)
    if has_account_transfer_route(normalized) or is_transfer_request(normalized):
        from banking.actions.accounts import transfer

        return transfer(normalized)

    demo_action = BANKING77_DEMO_HANDLERS.get(intent)
    if demo_action:
        return demo_action(normalized)
    if is_vague_message(normalized):
        classification = st.session_state.get("last_classification")
        if classification:
            return vague_clarification_response(classification, raw_text=text)
    return banking77_info_response(intent)
