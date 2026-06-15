"""Text formatting helpers."""
from __future__ import annotations

import re


def format_money(amount: float) -> str:
    return f"${amount:,.2f}"


def clean_bot_response(text: object) -> str:
    """Remove Markdown emphasis markers from bot text before showing it in the custom chat UI."""
    cleaned = str(text)
    cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"__(.*?)__", r"\1", cleaned, flags=re.DOTALL)
    cleaned = cleaned.replace("**", "")
    return cleaned
