"""Banking77 ML classifier."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from banking.intent.labels import (
    BANKING77_TO_DEMO,
    CONFUSION_RULES,
    INTENT_DISPLAY_NAMES,
    MODEL_ID,
    VAGUE_SINGLE_WORDS,
)

@dataclass
class ClassificationResult:
    intent: str
    confidence: float
    alternatives: List[Tuple[str, float]] = field(default_factory=list)
    demo_action: Optional[str] = None
    used_context: bool = False
    disambiguated: bool = False


def humanize_intent(intent: str) -> str:
    return INTENT_DISPLAY_NAMES.get(intent, intent.replace("_", " ").title())


def is_vague_message(text: str) -> bool:
    lowered = text.lower().strip()
    if not lowered or len(lowered) < 3:
        return True
    tokens = re.findall(r"[a-z']+", lowered)
    if len(tokens) <= 2:
        return True
    if len(tokens) == 1 and tokens[0] in VAGUE_SINGLE_WORDS:
        return True
    vague_phrases = [
        "money thing", "card thing", "bank stuff", "not sure", "something wrong",
        "having issues", "need help", "can you help", "what about", "blah",
        "idk", "unsure", "confused", "problem with", "issue with",
    ]
    return any(phrase in lowered for phrase in vague_phrases)


from banking.parsing.normalize import expand_vague_user_message, normalize_user_message


def expand_vague_query(text: str, context: Optional[str] = None) -> Tuple[str, bool]:
    """Enrich short/vague queries with recent conversation context."""
    expanded, was_expanded = expand_vague_user_message(text, context=context)
    return normalize_user_message(expanded), was_expanded


def apply_disambiguation(text: str, top_intents: List[Tuple[str, float]]) -> Optional[str]:
    """Keyword overrides for known Banking77 confusion pairs."""
    lowered = text.lower()
    for phrases, intent in CONFUSION_RULES:
        if any(phrase in lowered for phrase in phrases):
            return intent

    if len(top_intents) >= 2:
        top1, score1 = top_intents[0]
        top2, score2 = top_intents[1]
        if score1 - score2 < 0.12:
            pairs = {
                frozenset({"virtual_card_not_working", "getting_virtual_card"}),
                frozenset({"top_up_failed", "top_up_reverted"}),
                frozenset({"contactless_not_working", "lost_or_stolen_phone"}),
                frozenset({"transfer_into_account", "receiving_money"}),
                frozenset({"card_not_working", "virtual_card_not_working"}),
                frozenset({"declined_card_payment", "card_not_working"}),
            }
            if frozenset({top1, top2}) in pairs:
                for phrases, intent in CONFUSION_RULES:
                    if any(phrase in lowered for phrase in phrases):
                        return intent
    return None


def _load_classifier():
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_ID)
    model.eval()
    labels = model.config.id2label
    if isinstance(labels, dict):
        label_list = [labels[i] for i in range(len(labels))]
    else:
        label_list = list(labels)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    return model, tokenizer, label_list, device


def predict_banking77(text: str, top_k: int = 5) -> ClassificationResult:
    import torch

    model, tokenizer, label_list, device = get_cached_classifier()
    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=128,
    )
    inputs = {key: value.to(device) for key, value in inputs.items()}
    with torch.no_grad():
        logits = model(**inputs).logits
    probs = torch.softmax(logits, dim=-1)[0]
    values, indices = torch.topk(probs, k=min(top_k, len(label_list)))
    alternatives = [(label_list[idx.item()], values[i].item()) for i, idx in enumerate(indices)]
    top_intent, top_conf = alternatives[0]

    override = apply_disambiguation(text, alternatives)
    disambiguated = override is not None
    demo_action = None
    if override == "_internal_transfer":
        top_intent = "transfer_into_account"
        top_conf = max(top_conf, 0.85)
        demo_action = "transfer"
    elif override:
        top_intent = override
        top_conf = max(top_conf, 0.72)

    if demo_action is None:
        demo_action = BANKING77_TO_DEMO.get(top_intent)
    return ClassificationResult(
        intent=top_intent,
        confidence=top_conf,
        alternatives=alternatives,
        demo_action=demo_action,
        disambiguated=disambiguated,
    )


_classifier_cache = None


def get_classifier():
    global _classifier_cache
    if _classifier_cache is None:
        _classifier_cache = _load_classifier()
    return _classifier_cache


def get_cached_classifier():
    """Streamlit-friendly cached loader; falls back to module cache outside Streamlit."""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        if get_script_run_ctx() is not None:
            import streamlit as st

            @st.cache_resource(show_spinner="Loading Banking77 intent classifier…")
            def _cached():
                return _load_classifier()

            return _cached()
    except Exception:
        pass
    return get_classifier()


def classify_banking77(text: str, context: Optional[str] = None) -> ClassificationResult:
    expanded, used_context = expand_vague_query(text, context)
    try:
        return predict_banking77(expanded)
    except Exception:
        fallback = keyword_fallback_intent(expanded)
        return ClassificationResult(
            intent=fallback,
            confidence=0.4 if fallback != "general_banking" else 0.15,
            alternatives=[],
            demo_action=BANKING77_TO_DEMO.get(fallback),
            used_context=used_context,
        )


def keyword_fallback_intent(text: str) -> str:
    lowered = text.lower()
    for phrases, intent in CONFUSION_RULES:
        if any(phrase in lowered for phrase in phrases):
            return intent
    if any(w in lowered for w in ["balance", "how much", "funds"]):
        return "transfer_into_account"
    if "card" in lowered:
        return "card_not_working"
    if "transfer" in lowered:
        return "pending_transfer"
    return "general_banking"

