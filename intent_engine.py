"""Backward-compatible re-exports from the modular intent package."""
from banking.intent.classifier import ClassificationResult, classify_banking77, is_vague_message
from banking.intent.labels import BANKING77_LABELS, BANKING77_TO_DEMO
from banking.intent.responses import (
    banking77_info_response,
    build_intent_summary,
    humanize_intent,
    vague_clarification_response,
)

__all__ = [
    "BANKING77_LABELS",
    "BANKING77_TO_DEMO",
    "ClassificationResult",
    "banking77_info_response",
    "build_intent_summary",
    "classify_banking77",
    "humanize_intent",
    "is_vague_message",
    "vague_clarification_response",
]
