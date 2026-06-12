# Banking Chatbot App

A Streamlit mock banking assistant with checking, savings, debit card, rewards credit card, rewards points, card payments, mock loans, bill pay, disputes, travel notices, and appointment prompts.

## Run

```zsh
cd ~/Downloads
unzip banking_chatbot_app_scrollable_chat_fixed.zip
cd banking_chatbot_app
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

## Notes

This is a demo only. It uses mock accounts in Streamlit session state and does not connect to real banking systems.

### Rewards credit card payoff prompts

- `Pay off my rewards credit card.`
- `Pay my rewards card in full.`
- `Pay the full balance on my rewards card from checking.`
- `Make a payment so my rewards card balance is zero.`
- `I want nothing owed on my reward credit card.`

A rewards credit card is paid down; it is not loaded with cash like a prepaid card. In this demo, `add $50 to my rewards card` is treated as a payment toward the credit-card balance.

### Layout update

The Chat tab now keeps the message history inside a scrollable chat window while the Transaction Ledger and Intent Classification panel stay visible on the right. The old Prompt Guide tab is now named Example Prompts.
