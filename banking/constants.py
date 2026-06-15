"""Shared constants."""
from __future__ import annotations

ROUTING_NUMBER = "021000021"
MOCK_SUPPORT_NUMBER = "1-800-555-BANK"
REWARD_CATEGORIES = {
    "groceries": 3,
    "grocery": 3,
    "supermarket": 3,
    "restaurants": 2,
    "restaurant": 2,
    "dining": 2,
    "travel": 2,
    "hotel": 2,
    "flight": 2,
    "gas": 2,
    "fuel": 2,
    "other": 1,
}
LOAN_RULES = {
    "personal": {"label": "Personal Loan", "min_credit": 580, "min_income": 20_000, "max_income_multiplier": 0.50, "max_amount": 50_000, "base_apr": 8.5},
    "auto": {"label": "Auto Loan", "min_credit": 600, "min_income": 25_000, "max_income_multiplier": 0.75, "max_amount": 90_000, "base_apr": 6.5},
    "student": {"label": "Student Loan", "min_credit": 300, "min_income": 0, "max_income_multiplier": 1.25, "max_amount": 100_000, "base_apr": 5.5},
    "business": {"label": "Business Loan", "min_credit": 640, "min_income": 50_000, "max_income_multiplier": 1.50, "max_amount": 250_000, "base_apr": 9.5},
    "mortgage": {"label": "Mortgage", "min_credit": 620, "min_income": 40_000, "max_income_multiplier": 4.00, "max_amount": 900_000, "base_apr": 5.8},
}
