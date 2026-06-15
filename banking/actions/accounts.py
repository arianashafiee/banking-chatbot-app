"""Account, transfer, and balance actions."""
from __future__ import annotations

import math

import streamlit as st

from banking.constants import MOCK_SUPPORT_NUMBER
from banking.formatting import format_money
from banking.parsing.requests import is_full_credit_payoff_request
from banking.parsing.text import (
    account_from_text,
    money_from_text,
    reward_category_from_text,
    should_transfer_full_balance,
    transfer_accounts_from_text,
)
from banking.session import add_reward_history, add_transaction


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

