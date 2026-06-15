"""Chat UI components."""
from __future__ import annotations

import html

import streamlit as st
import streamlit.components.v1 as components

from banking.formatting import clean_bot_response

def render_scrollable_chat() -> None:
    """Render chat history inside a real fixed-height scrollable HTML pane."""
    message_blocks = []
    for message in st.session_state.messages:
        role = message.get("role", "assistant")
        is_user = role == "user"
        label = "You" if is_user else "Bank Bot"
        raw_content = message.get("content", "")
        if not is_user:
            raw_content = clean_bot_response(raw_content)
        safe_content = html.escape(str(raw_content)).replace("\n", "<br>")
        bubble_bg = "#e8f1ff" if is_user else "#f3f4f6"
        border = "#bfdbfe" if is_user else "#e5e7eb"
        align = "margin-left:auto;" if is_user else "margin-right:auto;"
        message_blocks.append(
            f"""
            <div class=\"chat-row\">
                <div class=\"chat-bubble\" style=\"background:{bubble_bg}; border-color:{border}; {align}\">
                    <div class=\"chat-label\">{label}</div>
                    <div class=\"chat-content\">{safe_content}</div>
                </div>
            </div>
            """
        )

    chat_html = f"""
    <!doctype html>
    <html>
    <head>
        <style>
            html, body {{
                margin: 0;
                padding: 0;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
                background: transparent;
            }}
            .chat-shell {{
                height: 355px;
                overflow-y: auto;
                overflow-x: hidden;
                border: 1px solid #d1d5db;
                border-radius: 12px;
                padding: 12px;
                background: #ffffff;
                box-sizing: border-box;
            }}
            .chat-row {{
                width: 100%;
                display: flex;
                margin-bottom: 10px;
            }}
            .chat-bubble {{
                max-width: 82%;
                border: 1px solid;
                border-radius: 13px;
                padding: 9px 11px;
                color: #111827;
                box-sizing: border-box;
                word-wrap: break-word;
                overflow-wrap: anywhere;
                line-height: 1.35;
            }}
            .chat-label {{
                font-size: 0.74rem;
                font-weight: 700;
                color: #4b5563;
                margin-bottom: 4px;
            }}
            .chat-content {{
                font-size: 0.94rem;
                white-space: normal;
            }}
        </style>
    </head>
    <body>
        <div id=\"chat-shell\" class=\"chat-shell\">
            {''.join(message_blocks)}
        </div>
        <script>
            const chat = document.getElementById('chat-shell');
            chat.scrollTop = chat.scrollHeight;
        </script>
    </body>
    </html>
    """
    components.html(chat_html, height=370, scrolling=False)

