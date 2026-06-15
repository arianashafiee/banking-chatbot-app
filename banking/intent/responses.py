"""Banking77 response templates."""
from __future__ import annotations

from typing import Dict

from banking.intent.classifier import ClassificationResult
from banking.intent.labels import INTENT_DISPLAY_NAMES


def humanize_intent(intent: str) -> str:
    return INTENT_DISPLAY_NAMES.get(intent, intent.replace("_", " ").title())

def banking77_info_response(intent: str) -> str:
    """Informative mock responses for all 77 Banking77 categories."""
    responses: Dict[str, str] = {
        "activate_my_card": (
            "To activate a new card in this demo, say: `activate my card`. "
            "You'll need the last four digits from the card mailer."
        ),
        "age_limit": (
            "You must be at least 18 to open an account independently. "
            "Teens 13–17 may qualify for a supervised account with a parent or guardian."
        ),
        "apple_pay_or_google_pay": (
            "I can link your card to Apple Pay and Google Pay in this demo. "
            "Try: `link my card to Apple Pay`."
        ),
        "atm_support": (
            "Our ATMs support withdrawals, deposits, and balance inquiries. "
            "If a machine kept your card, say `my card was swallowed by the ATM`."
        ),
        "automatic_top_up": (
            "Automatic top-ups can be enabled in Settings → Auto Reload. "
            "Choose a trigger balance and funding source (linked card or bank transfer)."
        ),
        "balance_not_updated_after_bank_transfer": (
            "Incoming bank transfers usually post within 1–3 business days. "
            "If it's been longer, I can flag the transfer for review."
        ),
        "balance_not_updated_after_cheque_or_cash_deposit": (
            "Cheque deposits may take 1–5 business days to clear depending on the amount. "
            "Cash deposits at branches or ATMs typically post same day."
        ),
        "beneficiary_not_allowed": (
            "That recipient may not be eligible for this transfer type. "
            "Check the country, currency, and account details, or try a domestic transfer."
        ),
        "cancel_transfer": (
            "If a transfer is still pending, I can cancel it. "
            "Try: `cancel my pending transfer`."
        ),
        "card_about_to_expire": (
            "Your card expiry date is printed on the front. "
            "Replacement cards are mailed automatically about 30 days before expiry."
        ),
        "card_acceptance": (
            "Our cards are accepted anywhere Visa/Mastercard is supported, "
            "including online, in-store, and contactless terminals."
        ),
        "card_arrival": (
            "New cards usually arrive within 5–7 business days after ordering. "
            "I can check delivery status if you ordered recently."
        ),
        "card_delivery_estimate": (
            "Standard delivery is 5–7 business days; express delivery is 2–3 business days where available."
        ),
        "card_linking": (
            "You can link your card to mobile wallets or external apps from the Cards section. "
            "Try: `link my card to Google Pay`."
        ),
        "card_not_working": (
            "If your card isn't working, I can review its status and issue a replacement if needed. "
            "Tell me whether it's declined, damaged, or not showing in the app."
        ),
        "card_payment_fee_charged": (
            "Some merchants or cross-border payments may include a small processing fee. "
            "I can locate the fee on your statement if you share the date and amount."
        ),
        "card_payment_not_recognised": (
            "I can help identify an unfamiliar charge. "
            "Share the merchant name, amount, and date—or say `show my recent transactions`."
        ),
        "card_payment_wrong_exchange_rate": (
            "International charges use the network rate at the time of settlement plus any markup. "
            "I can show the rate applied on a specific transaction."
        ),
        "card_swallowed": (
            "If an ATM retained your card, it will usually be available for pickup at the branch within 24 hours. "
            "I can freeze the card immediately and order a replacement."
        ),
        "cash_withdrawal_charge": (
            "Out-of-network ATM withdrawals may incur a fee (typically $2–$3). "
            "In-network ATM withdrawals are free in this demo."
        ),
        "cash_withdrawal_not_recognised": (
            "I can trace an ATM withdrawal if you share the location, date, and amount. "
            "Try: `show my recent transactions`."
        ),
        "change_pin": (
            "Change your PIN in the app under Security → Change PIN, or at any branch ATM. "
            "The new PIN is active immediately."
        ),
        "compromised_card": (
            "If you suspect fraud, I'll block the card right away and review recent activity. "
            "Try: `I think my card was compromised`."
        ),
        "contactless_not_working": (
            "If contactless tap isn't working, I can reset contactless on your card. "
            "Try: `contactless not working`."
        ),
        "country_support": (
            "We support accounts in the US, UK, and EU for this demo. "
            "Card usage abroad may require a travel notice."
        ),
        "declined_card_payment": (
            "Declines can happen due to insufficient funds, merchant blocks, or security holds. "
            "I can check your balance and card status."
        ),
        "declined_cash_withdrawal": (
            "ATM withdrawals may be declined if you exceed daily limits or the ATM is out of service. "
            "Check your balance and try an in-network ATM."
        ),
        "declined_transfer": (
            "Transfers can be declined if limits are exceeded or recipient details are incorrect. "
            "Verify the amount, destination, and available balance."
        ),
        "direct_debit_payment_not_recognised": (
            "Direct debits are recurring pulls authorized by you. "
            "I can list recent direct debits if you share the merchant or amount."
        ),
        "disposable_card_limits": (
            "Disposable virtual cards have a lower daily spend cap and expire after one use or 24 hours, "
            "whichever comes first."
        ),
        "edit_personal_details": (
            "Update your address, phone, or email in Profile → Personal Details. "
            "Some changes may require identity verification."
        ),
        "exchange_charge": (
            "Foreign exchange transactions may include a conversion fee (typically 0.5–2%). "
            "I can show the fee breakdown on a specific charge."
        ),
        "exchange_rate": (
            "Exchange rates follow the card network's daily rate. "
            "Ask about a specific transaction for the exact rate applied."
        ),
        "exchange_via_app": (
            "You can convert between supported currencies in the app under Exchange. "
            "Rates refresh every 60 seconds during market hours."
        ),
        "extra_charge_on_statement": (
            "Unexpected fees may be merchant surcharges or service charges. "
            "Share the line item and I'll explain it or start a dispute."
        ),
        "failed_transfer": (
            "Failed transfers are usually returned to your account within 1 business day. "
            "I can check whether a recent transfer failed."
        ),
        "fiat_currency_support": (
            "Supported fiat currencies in this demo: USD, EUR, and GBP. "
            "Crypto is not supported."
        ),
        "get_disposable_virtual_card": (
            "I can issue a disposable virtual card for one-time online purchases. "
            "Try: `get a disposable virtual card`."
        ),
        "get_physical_card": (
            "Order a physical card from Cards → Order Physical Card. "
            "Delivery takes about 5 business days."
        ),
        "getting_spare_card": (
            "Spare cards can be ordered for a $5 fee and share the same account. "
            "Say: `order a spare card`."
        ),
        "getting_virtual_card": (
            "Virtual cards are available instantly in the app under Cards → Add Virtual Card."
        ),
        "lost_or_stolen_card": (
            "I'll freeze your card immediately and send a replacement. "
            "Try: `I lost my card` or `my card was stolen`."
        ),
        "lost_or_stolen_phone": (
            "If your phone is lost, sign in on another device and revoke app access. "
            "Your cards remain protected; you can also freeze them as a precaution."
        ),
        "order_physical_card": (
            "I can order a physical card to your registered address. "
            "Try: `order a physical card`."
        ),
        "passcode_forgotten": (
            "Reset your app passcode via email or SMS verification on the login screen. "
            "Choose 'Forgot passcode' to start."
        ),
        "pending_card_payment": (
            "Pending card payments usually clear within 1–3 business days. "
            "Merchants may place a temporary hold before the final amount posts."
        ),
        "pending_cash_withdrawal": (
            "Some ATM withdrawals show as pending until the network settles (usually same day)."
        ),
        "pending_top_up": (
            "Top-ups from a linked card typically complete within minutes. "
            "Bank-transfer top-ups may take 1–3 business days."
        ),
        "pending_transfer": (
            "Pending transfers usually complete within a few hours for internal transfers "
            "or 1–3 business days for external transfers."
        ),
        "pin_blocked": (
            "After too many incorrect PIN attempts, the PIN is blocked for security. "
            "I can reset PIN attempts—try: `my pin is blocked`."
        ),
        "receiving_money": (
            "Incoming transfers appear in your account once the sender's bank releases the funds. "
            "Domestic transfers usually arrive same day."
        ),
        "Refund_not_showing_up": (
            "Refunds from merchants can take 5–10 business days to appear. "
            "If it's been longer, I can trace the refund with the merchant reference."
        ),
        "request_refund": (
            "I can open a refund request for a specific charge. "
            "Share the merchant, amount, and reason—or say `dispute a charge`."
        ),
        "reverted_card_payment?": (
            "A reverted payment means the merchant or network reversed the charge. "
            "Funds return to your available balance within 3–5 business days."
        ),
        "supported_cards_and_currencies": (
            "We support Visa and Mastercard in USD, EUR, and GBP. "
            "Physical, virtual, and disposable cards are available."
        ),
        "terminate_account": (
            "To close your account, pending transfers must settle first. "
            "Try: `close my account` and I'll walk you through the demo closure flow."
        ),
        "top_up_by_bank_transfer_charge": (
            "Bank-transfer top-ups are free in this demo. Some partner banks may charge their own fee."
        ),
        "top_up_by_card_charge": (
            "Top-ups from a debit card are free; credit-card top-ups may incur a 1% fee."
        ),
        "top_up_by_cash_or_cheque": (
            "Cash or cheque top-ups can be made at a branch or participating ATM. "
            "Cheques may take several days to clear."
        ),
        "top_up_failed": (
            "Failed top-ups are often due to issuer declines or daily limits. "
            "Try a smaller amount or a different funding source."
        ),
        "top_up_limits": (
            "Daily top-up limits: $5,000 by card, $25,000 by bank transfer in this demo."
        ),
        "top_up_reverted": (
            "A reverted top-up means the funding source reversed the charge. "
            "Funds are removed from your balance; try topping up again."
        ),
        "topping_up_by_card": (
            "Top up instantly with a linked debit or credit card. "
            "Try: `deposit $100 into checking` in this demo."
        ),
        "transaction_charged_twice": (
            "Duplicate charges are often pending authorizations that drop off. "
            "If both posted, I can dispute the duplicate—try: `I was charged twice`."
        ),
        "transfer_fee_charged": (
            "Domestic transfers are free. International transfers may include a flat fee plus FX markup."
        ),
        "transfer_into_account": (
            "To see your balances in this demo, ask: `what are my current balances`."
        ),
        "transfer_not_received_by_recipient": (
            "If the recipient hasn't received funds, verify their details and allow 1–3 business days. "
            "I can trace the transfer with the reference number."
        ),
        "transfer_timing": (
            "Internal transfers: instant. Domestic external: same day to 1 business day. "
            "International: 1–5 business days."
        ),
        "unable_to_verify_identity": (
            "Verification can fail if documents are blurry or expired. "
            "Try again with a well-lit photo of a valid ID and a recent proof of address."
        ),
        "verify_my_identity": (
            "Identity verification is required for certain limits and features. "
            "Complete it in Profile → Verify Identity with a photo ID and selfie."
        ),
        "verify_source_of_funds": (
            "For large transfers we may ask for proof of income or source of funds. "
            "Upload documents securely in the compliance section."
        ),
        "verify_top_up": (
            "First-time top-ups from a new card may require a small verification charge "
            "that is immediately refunded."
        ),
        "virtual_card_not_working": (
            "If your virtual card fails online, try regenerating it or check merchant 3-D Secure requirements. "
            "I can issue a replacement virtual card in this demo."
        ),
        "visa_or_mastercard": (
            "We issue both Visa and Mastercard products. Availability may vary by region and account type."
        ),
        "why_verify_identity": (
            "Identity verification helps prevent fraud and meets regulatory requirements for financial services."
        ),
        "wrong_amount_of_cash_received": (
            "If an ATM dispensed the wrong amount, keep your receipt and contact us within 48 hours. "
            "We'll investigate with the ATM operator."
        ),
        "wrong_exchange_rate_for_cash_withdrawal": (
            "ATM FX rates include a network spread. I can compare the rate on your receipt to the official rate "
            "for that date."
        ),
    }
    return responses.get(intent, responses.get("card_not_working", "I can help with banking questions—try `help` for examples."))


def vague_clarification_response(result: ClassificationResult, original_text: str = "") -> str:
    """Helpful response when the message is vague but we have ML guesses."""
    primary = humanize_intent(result.intent)
    alts = [humanize_intent(name) for name, _ in result.alternatives[1:3]]
    quoted = f' ("{original_text}")' if original_text else ""
    lines = [
        f"Your message looks a bit open-ended{quoted}, "
        f"so I'm treating it as: **{primary}** ({result.confidence:.0%} confidence)."
    ]
    if alts:
        lines.append(f"Other possibilities: {', '.join(alts)}.")
    lines.append("")
    lines.append(banking77_info_response(result.intent))
    lines.append("")
    lines.append(
        "If that's not what you meant, add a few details—e.g. amount, account, or card type—or try one of the examples in the **Example Prompts** tab."
    )
    return "\n".join(lines)


def build_intent_summary(result: ClassificationResult) -> str:
    parts = [f"{result.intent} ({result.confidence:.1%})"]
    if result.alternatives[1:3]:
        alt_text = ", ".join(f"{name} ({score:.1%})" for name, score in result.alternatives[1:3])
        parts.append(f"alternatives: {alt_text}")
    if result.used_context:
        parts.append("context-expanded")
    if result.disambiguated:
        parts.append("rule-disambiguated")
    return " | ".join(parts)

