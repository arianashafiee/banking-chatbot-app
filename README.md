# Banking Chatbot App

A Streamlit mock banking assistant with **Banking77 intent classification** (77 categories).

## Run

```zsh
cd banking-bot/banking_chatbot_app
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

## Project structure

```
banking_chatbot_app/
├── app.py                      # Streamlit entry point
├── intent_engine.py            # Backward-compatible re-exports
└── banking/
    ├── models.py               # Account/Transaction dataclasses, defaults
    ├── constants.py            # Routing number, reward categories, loan rules
    ├── formatting.py           # Money formatting, response cleanup
    ├── session.py              # Streamlit session state helpers
    ├── chatbot.py              # Main reply orchestration
    ├── parsing/
    │   ├── text.py             # Money/account text parsing
    │   └── requests.py         # Deposit/transfer/balance request detection
    ├── intent/
    │   ├── labels.py           # 77 Banking77 categories + mappings
    │   ├── classifier.py       # DistilBERT ML classifier
    │   ├── responses.py        # Per-intent info + vague-message replies
    │   ├── demo_rules.py       # Keyword-based demo intent rules
    │   ├── banking77_actions.py# Banking77 → mock action handlers
    │   └── router.py           # Hybrid intent routing
    ├── actions/
    │   ├── accounts.py         # Deposits, transfers, balances, cards
    │   ├── rewards.py          # Points and redemption
    │   ├── loans.py            # Mock loan pre-qualification
    │   └── services.py         # Bill pay, routing, disputes, help
    └── ui/
        ├── chat.py             # Scrollable chat widget
        └── dashboard.py        # Full Streamlit layout
```

## Notes

Demo only — mock accounts in Streamlit session state, no real banking connections.
