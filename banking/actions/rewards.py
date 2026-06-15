"""Rewards program actions."""
from __future__ import annotations

import math
import re
from typing import Optional

import streamlit as st

from banking.actions.accounts import credit_owed, reward_cash_value
from banking.formatting import format_money
from banking.parsing.text import money_from_text
from banking.session import add_reward_history, add_transaction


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

