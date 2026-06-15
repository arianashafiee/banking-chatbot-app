"""Data models and default mock account data."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass
class Account:
    name: str
    account_type: str
    last4: str
    balance: float
    interest_rate: float = 0.0
    credit_limit: float = 0.0


@dataclass
class Transaction:
    id: str
    timestamp: str
    action: str
    account: str
    amount: float
    note: str
    balance_after: float


DEFAULT_ACCOUNTS: Dict[str, Account] = {
    "checking": Account("Everyday Checking", "checking", "1042", 1575.25, 0.0),
    "savings": Account("High-Yield Savings", "savings", "8891", 4250.00, 4.10),
    # In this demo, a negative credit balance means the customer owes money.
    "credit": Account("Rewards Credit Card", "credit", "7318", -318.47, 0.0, 2500.00),
}

DEFAULT_CARDS = {
    "debit": {"last4": "4421", "status": "active", "linked_account": "checking"},
    "credit": {"last4": "7318", "status": "active", "linked_account": "credit"},
}

DEFAULT_REWARDS = {
    "points": 12_850,
    "point_value": 0.01,
    "history": [
        {
            "timestamp": "2026-06-01 09:15 AM",
            "action": "Earned",
            "points": 450,
            "value": 4.50,
            "note": "Mock grocery purchase bonus",
        },
        {
            "timestamp": "2026-05-28 02:10 PM",
            "action": "Redeemed",
            "points": -2_500,
            "value": -25.00,
            "note": "Statement credit redemption",
        },
    ],
}
