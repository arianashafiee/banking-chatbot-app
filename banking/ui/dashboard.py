"""Streamlit dashboard layout."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from banking.actions.accounts import (
    available_credit,
    credit_card_payment,
    credit_card_purchase,
    credit_owed,
    deposit,
    reward_cash_value,
    transfer,
    withdraw,
)
from banking.actions.loans import LOAN_RULES, accept_loan_offer, mock_loan_response
from banking.actions.rewards import redeem_rewards
from banking.actions.services import bill_pay_response
from banking.chatbot import chatbot_reply
from banking.formatting import clean_bot_response, format_money
from banking.intent.labels import BANKING77_LABELS
from banking.intent.router import detect_intent
from banking.session import initialize_state, reset_demo
from banking.ui.chat import render_scrollable_chat


def render_app() -> None:
    st.set_page_config(page_title="Banking Chatbot", page_icon="🏦", layout="wide")
    initialize_state()

    st.title("🏦 Banking Chatbot")
    st.caption(
        "A mock banking assistant with accounts, cards, rewards, loan pre-qualification, "
        "bill pay, and chat automation."
    )

    st.markdown(
        """
        <style>
        div[data-testid="stVerticalBlock"]:has(.ledger-intent-panel) {
            position: sticky;
            top: 0.75rem;
            align-self: flex-start;
        }
        .small-muted {
            color: #6b7280;
            font-size: 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.header("Mock Bank Dashboard")
        if st.button("Reset demo data"):
            reset_demo()
            st.rerun()

        st.divider()
        st.subheader("Accounts")
        for key, acct in st.session_state.accounts.items():
            if key == "credit":
                st.metric(
                    label=f"{acct['name']} ••••{acct['last4']}",
                    value=f"{format_money(credit_owed())} owed",
                    delta=f"Avail. {format_money(available_credit())}",
                )
            else:
                st.metric(
                    label=f"{acct['name']} ••••{acct['last4']}",
                    value=format_money(acct["balance"]),
                    delta=f"{acct['interest_rate']}% APY" if acct["interest_rate"] else None,
                )

        st.subheader("Cards")
        for card_type, card in st.session_state.cards.items():
            st.write(f"**{card_type.title()} card ••••{card['last4']}** — `{card['status']}`")

        st.subheader("Rewards")
        st.metric(
            "Points",
            f"{st.session_state.rewards['points']:,}",
            f"≈ {format_money(reward_cash_value())}",
        )

        if st.session_state.loan_offer:
            st.subheader("Pending Loan Offer")
            offer = st.session_state.loan_offer
            st.write(f"**{offer['label']}** — {format_money(offer['amount'])}")
            st.write(f"APR `{offer['apr']:.2f}%` | Payment `{format_money(offer['monthly_payment'])}/mo`")
            if st.button("Accept loan offer"):
                reply = accept_loan_offer()
                st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
                st.rerun()

    main_tab, actions_tab, rewards_tab, loans_tab, guide_tab = st.tabs(
        ["Chat", "Quick Actions", "Rewards Card", "Loans", "Example Prompts"]
    )

    with main_tab:
        chat_col, data_col = st.columns([1.2, 1])
        with chat_col:
            st.subheader("Chat")
            st.caption("Chat history is a fixed-height scroll box; scroll inside it to review older messages.")
            render_scrollable_chat()

            user_input = st.chat_input("Ask a banking question or request an action...")
            if user_input:
                st.session_state.messages.append({"role": "user", "content": user_input})
                response = clean_bot_response(chatbot_reply(user_input))
                st.session_state.messages.append({"role": "assistant", "content": response})
                st.rerun()

        with data_col:
            st.markdown('<span class="ledger-intent-panel"></span>', unsafe_allow_html=True)
            st.subheader("Transaction Ledger")
            if st.session_state.transactions:
                df = pd.DataFrame(st.session_state.transactions)
                st.dataframe(df, use_container_width=True, hide_index=True, height=330)
            else:
                st.info("No transactions yet. Use the chat or quick action panel to create one.")

            st.subheader("Intent Classification")
            st.write("Demo action intent:", f"`{st.session_state.last_intent}`")
            st.write(
                "Banking77 category:",
                f"`{st.session_state.banking77_intent}`",
                f"({st.session_state.banking77_confidence:.1%} confidence)",
            )
            if st.session_state.banking77_alternatives:
                alt_lines = [
                    f"- `{name}` ({score:.1%})"
                    for name, score in st.session_state.banking77_alternatives[:3]
                ]
                st.caption("Top alternatives:\n" + "\n".join(alt_lines))
            st.caption(f"Last prompt: {st.session_state.last_prompt}")
            sample = st.text_input("Test another prompt", value="my virtual card won't work")
            sample_intent = detect_intent(sample)
            st.write("Detected demo intent:", f"`{sample_intent}`")
            st.write(
                "Banking77:",
                f"`{st.session_state.banking77_intent}` ({st.session_state.banking77_confidence:.1%})",
            )
            with st.expander(f"All {len(BANKING77_LABELS)} Banking77 categories"):
                st.code("\n".join(BANKING77_LABELS))

    with actions_tab:
        st.subheader("Quick Banking Actions")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("### Deposit / Withdraw")
            dw_action = st.selectbox("Action", ["Deposit", "Withdraw"], key="dw_action")
            dw_account = st.selectbox("Account", ["checking", "savings"], key="dw_account")
            dw_amount = st.number_input("Amount", min_value=0.0, step=10.0, format="%.2f", key="dw_amount")
            if st.button("Run deposit/withdraw"):
                reply = (
                    deposit(f"deposit ${dw_amount} into {dw_account}")
                    if dw_action == "Deposit"
                    else withdraw(f"withdraw ${dw_amount} from {dw_account}")
                )
                st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
                st.rerun()
        with col2:
            st.markdown("### Transfer")
            from_account = st.selectbox("From", ["checking", "savings"], key="transfer_from")
            to_account = st.selectbox("To", ["savings", "checking"], key="transfer_to")
            transfer_amount = st.number_input(
                "Transfer amount", min_value=0.0, step=10.0, format="%.2f", key="transfer_amount"
            )
            if st.button("Run transfer"):
                reply = transfer(f"transfer ${transfer_amount} from {from_account} to {to_account}")
                st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
                st.rerun()
        with col3:
            st.markdown("### Credit Card / Bills")
            card_payment = st.number_input(
                "Card payment", min_value=0.0, step=10.0, format="%.2f", key="card_payment"
            )
            if st.button("Pay credit card"):
                reply = credit_card_payment(f"pay ${card_payment} to my credit card from checking")
                st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
                st.rerun()
            if st.button("Pay rewards card in full"):
                reply = credit_card_payment("pay off my rewards card from checking")
                st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
                st.rerun()
            bill_amount = st.number_input(
                "Bill amount", min_value=0.0, step=10.0, format="%.2f", key="bill_amount"
            )
            if st.button("Pay mock bill"):
                reply = bill_pay_response(f"pay bill ${bill_amount}")
                st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
                st.rerun()

    with rewards_tab:
        st.subheader("Rewards Credit Card")
        r1, r2, r3, r4 = st.columns(4)
        r1.metric("Rewards Points", f"{st.session_state.rewards['points']:,}")
        r2.metric("Cashback Value", format_money(reward_cash_value()))
        r3.metric("Amount Owed", format_money(credit_owed()))
        r4.metric("Available Credit", format_money(available_credit()))

        st.markdown("### Mock Purchase to Earn Points")
        purchase_col1, purchase_col2, purchase_col3 = st.columns(3)
        purchase_amount = purchase_col1.number_input(
            "Purchase amount", min_value=0.0, step=10.0, format="%.2f", key="purchase_amount"
        )
        purchase_category = purchase_col2.selectbox(
            "Category", ["groceries", "restaurants", "travel", "gas", "other"], key="purchase_category"
        )
        if purchase_col3.button("Charge rewards card"):
            reply = credit_card_purchase(
                f"charge ${purchase_amount} in {purchase_category} on my rewards card"
            )
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()

        st.markdown("### Pay Rewards Card")
        payoff_col1, payoff_col2 = st.columns(2)
        payoff_col1.info(f"Current amount owed: {format_money(credit_owed())}")
        if payoff_col2.button("Pay full rewards-card balance from checking"):
            reply = credit_card_payment("pay off my rewards card from checking")
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()

        st.markdown("### Redeem Rewards")
        redeem_col1, redeem_col2, redeem_col3 = st.columns(3)
        redeem_amount = redeem_col1.number_input(
            "Cashback dollars to redeem", min_value=0.0, step=5.0, format="%.2f", key="redeem_amount"
        )
        redeem_destination = redeem_col2.selectbox(
            "Redeem to", ["statement credit", "checking cash"], key="redeem_destination"
        )
        if redeem_col3.button("Redeem rewards"):
            if redeem_destination == "statement credit":
                reply = redeem_rewards(f"redeem ${redeem_amount} cashback as statement credit")
            else:
                reply = redeem_rewards(f"convert ${redeem_amount} rewards to checking cash")
            st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
            st.rerun()

        st.markdown("### Rewards History")
        rewards_df = pd.DataFrame(st.session_state.rewards["history"])
        st.dataframe(rewards_df, use_container_width=True, hide_index=True)

    with loans_tab:
        st.subheader("Mock Loan Pre-Qualification")
        loan_col1, loan_col2 = st.columns(2)
        with loan_col1:
            loan_type = st.selectbox(
                "Loan type", list(LOAN_RULES.keys()), format_func=lambda x: LOAN_RULES[x]["label"]
            )
            loan_amount = st.number_input("Desired loan amount", min_value=0.0, step=1000.0, format="%.2f")
            income = st.number_input("Yearly income", min_value=0.0, step=1000.0, format="%.2f")
            score = st.number_input("Credit score", min_value=0, max_value=900, value=720, step=1)
            if st.button("Run mock pre-qualification"):
                reply = mock_loan_response(
                    f"{loan_type} loan for ${loan_amount}, income {income}, credit score {score}"
                )
                st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
                st.rerun()
            if st.session_state.loan_offer and st.button(
                "Accept current loan offer", key="accept_current_loan_offer_tab"
            ):
                reply = accept_loan_offer()
                st.session_state.messages.append({"role": "assistant", "content": clean_bot_response(reply)})
                st.rerun()

        with loan_col2:
            st.markdown("### Loan Rules in This Demo")
            rules_df = pd.DataFrame([
                {
                    "Loan": value["label"],
                    "Min Credit": value["min_credit"],
                    "Min Income": format_money(value["min_income"]),
                    "Max Amount": format_money(value["max_amount"]),
                    "Income Multiplier": f"{value['max_income_multiplier']}x",
                }
                for value in LOAN_RULES.values()
            ])
            st.dataframe(rules_df, use_container_width=True, hide_index=True)
            st.markdown("### Active Mock Loans")
            if st.session_state.active_loans:
                loans_df = pd.DataFrame(st.session_state.active_loans)
                st.dataframe(loans_df, use_container_width=True, hide_index=True)
            else:
                st.info("No active mock loans yet. Pre-qualify, then accept an offer.")

    with guide_tab:
        st.subheader("Example Prompts")
        st.markdown(
            """
**Rewards**
- `Show my rewards points.`
- `How many cashback rewards do I have?`
- `Redeem my rewards.`
- `Redeem $25 cashback.`
- `Use my points for a statement credit.`
- `Convert my rewards to cash.`
- `Show my rewards history.`
- `Charge $120 in groceries on my rewards card.`
- `I spent $500 on groceries on my rewards card.`

**Loans**
- `Can I apply for a loan?`
- `personal loan for $10,000, income 50k to 70k, credit score 720`
- `personal loan for $10,000, income 50k to 70k, credit score 0`
- `mortgage for $400,000, income 120k, credit score 720`
- `accept loan offer`

**Accounts and cards**
- `Can I add money to my debit card?`
- `Can I add money to my credit card?`
- `Pay $100 to my credit card from checking.`
- `Pay off my rewards credit card.`
- `Pay my rewards card in full.`
- `Make a payment so my rewards card balance is zero.`
- `Move all from checking to savings.`
- `Deactivate my rewards card.`

**Broader bank tasks**
- `Pay my electric bill $85.`
- `Set a travel notice.`
- `Dispute a charge.`
- `Order checks.`
- `Schedule a banker appointment.`
"""
        )

    st.warning(
        "Demo only: this app uses mock accounts stored in Streamlit session state. "
        "It does not connect to real banks or process real transactions."
    )
