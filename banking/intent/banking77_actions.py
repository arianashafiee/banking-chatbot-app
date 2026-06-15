"""Handlers mapped from Banking77 intents."""
from __future__ import annotations

import streamlit as st

from banking.actions.accounts import credit_owed
from banking.formatting import format_money
from banking.session import add_transaction

def wallet_link_response(_: str) -> str:
    card_type = "credit" if st.session_state.cards["credit"]["status"] == "active" else "debit"
    st.session_state.cards[card_type]["status"] = "active"
    last4 = st.session_state.cards[card_type]["last4"]
    return (
        f"Done — card ending in {last4} is linked to Apple Pay and Google Pay in this demo. "
        "Use your phone at contactless terminals."
    )


def contactless_fix_response(_: str) -> str:
    card_type = "debit"
    last4 = st.session_state.cards[card_type]["last4"]
    return (
        f"Contactless payments are re-enabled on your {card_type} card ending in {last4}. "
        "Try tapping again within the next 2 minutes."
    )


def change_pin_response(_: str) -> str:
    return (
        "PIN change started. Open the mobile app → Security → Change PIN and confirm with your passcode. "
        "The new PIN is active immediately in this demo."
    )


def unblock_pin_response(_: str) -> str:
    last4 = st.session_state.cards["debit"]["last4"]
    return f"PIN attempts reset for card ending in {last4}. You can try your PIN again now."


def declined_payment_response(_: str) -> str:
    return (
        f"Your last declined payment likely exceeded available funds or daily limits. "
        f"Checking balance: {format_money(st.session_state.accounts['checking']['balance'])}. "
        f"Credit owed: {format_money(credit_owed())}."
    )


def issue_virtual_card_response(_: str) -> str:
    return (
        "Disposable virtual card issued in this demo: ending in 3381, $150 daily limit, valid until 03/2027. "
        "Use it for one-time online purchases."
    )


def order_physical_card_response(_: str) -> str:
    return (
        "Physical card ordered to your registered address (ending in 2044). "
        "Expected delivery in 4–5 business days."
    )


def card_not_working_response(_: str) -> str:
    return (
        "I flagged your card for review and issued a temporary replacement virtual card ending in 9934. "
        "Your original card remains frozen until the review completes."
    )


def card_delivery_response(_: str) -> str:
    return (
        "Your physical card is in transit. Estimated delivery: 4–5 business days via tracked mail. "
        "You can activate it in the app once it arrives."
    )


def card_expiry_response(_: str) -> str:
    return (
        "Your debit card expires 08/2027. A replacement will be mailed automatically about 30 days before expiry."
    )


def pending_payment_response(_: str) -> str:
    return "A $27.50 card payment to City Utilities is pending and should clear within 24 hours."


def unrecognized_payment_response(_: str) -> str:
    txs = st.session_state.transactions[:1]
    if txs:
        tx = txs[0]
        return f"The most recent charge is {tx['note']} for {format_money(abs(tx['amount']))} on {tx['account']}."
    return "Share the merchant, amount, and date and I can locate the charge—or say `show my transactions`."


def supported_products_response(_: str) -> str:
    return "We support Visa and Mastercard in USD, EUR, and GBP. Physical, virtual, and disposable cards are available."


def terminate_account_response(_: str) -> str:
    return (
        "Account closure request received. All cards will be blocked within 24 hours after pending transfers settle. "
        "This is a mock closure only."
    )


def top_up_issue_response(_: str) -> str:
    st.session_state.accounts["checking"]["balance"] += 50.00
    add_transaction("Top-up credit", "checking", 50.00, "Temporary credit while top-up is investigated")
    return (
        "Your last top-up failed at the issuer. I credited a temporary $50.00 to checking while we investigate. "
        f"New checking balance: {format_money(st.session_state.accounts['checking']['balance'])}."
    )


def pending_transfer_response(_: str) -> str:
    return (
        "No pending external transfers in this demo, but internal transfers complete instantly. "
        "Try: `transfer $50 from checking to savings`."
    )


def cancel_transfer_response(_: str) -> str:
    return "If a transfer is still pending, it has been canceled and funds returned to your account in this demo."


BANKING77_DEMO_HANDLERS = {
    "wallet_link": wallet_link_response,
    "contactless_fix": contactless_fix_response,
    "change_pin": change_pin_response,
    "unblock_pin": unblock_pin_response,
    "declined_payment": declined_payment_response,
    "issue_virtual_card": issue_virtual_card_response,
    "order_physical_card": order_physical_card_response,
    "card_not_working": card_not_working_response,
    "card_delivery": card_delivery_response,
    "card_expiry": card_expiry_response,
    "pending_payment": pending_payment_response,
    "unrecognized_payment": unrecognized_payment_response,
    "supported_products": supported_products_response,
    "terminate_account": terminate_account_response,
    "top_up_issue": top_up_issue_response,
    "pending_transfer": pending_transfer_response,
    "cancel_transfer": cancel_transfer_response,
}
