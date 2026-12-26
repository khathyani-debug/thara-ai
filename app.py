import json
import os
import uuid
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from header import render_logo

AI_NAME = "Thara AI"
HISTORY_FILE = "chat_history.json"

st.set_page_config(page_title=AI_NAME, page_icon="🤖", initial_sidebar_state="collapsed")

# Fixed top-left hamburger (☰) button + chat bubble alignment
st.markdown(
    """
    <style>
    /* Fixed ☰ button at top-left (arrow position) */
    div.stButton > button[kind="secondary"]#thara-menu-btn,
    .thara-hamburger-wrap button {
        position: fixed !important;
        top: 12px !important;
        left: 14px !important;
        z-index: 999999 !important;
        width: 44px !important;
        height: 44px !important;
        border-radius: 10px !important;
        font-size: 20px !important;
        padding: 0 !important;
        background: rgba(255, 255, 255, 0.92) !important;
        color: #111827 !important;
        border: 1px solid rgba(0, 0, 0, 0.14) !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12) !important;
    }

    /* Chat bubble alignment: User right, AI left */
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
        flex-direction: row-reverse;
        text-align: right;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
        background-color: #1f4e78;
        color: #ffffff;
        border-radius: 16px 16px 4px 16px;
        padding: 10px 14px;
        max-width: 82%;
        margin-left: auto;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
        flex-direction: row;
        text-align: left;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] {
        background-color: rgba(128, 128, 128, 0.16);
        border-radius: 16px 16px 16px 4px;
        padding: 10px 14px;
        max-width: 82%;
        margin-right: auto;
    }
    [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessageContent"] pre,
    [data-testid="stChatMessageContent"] ul,
    [data-testid="stChatMessageContent"] ol {
        margin-bottom: 0.35rem;
        text-align: left;
        word-wrap: break-word;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def load_all_chats() -> dict:
    if not os.path.exists(HISTORY_FILE):
        return {}
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_all_chats(chats: dict) -> None:
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(chats, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def create_new_chat(chats: dict) -> str:
    chat_id = str(uuid.uuid4())[:8]
    chats[chat_id] = {
        "title": "নতুন চ্যাট",
        "updated_at": datetime.now().strftime("%d %b %H:%M"),
        "messages": [],
    }
    save_all_chats(chats)
    return chat_id


if "chats" not in st.session_state:
    st.session_state.chats = load_all_chats()

if not st.session_state.chats:
    first_id = create_new_chat(st.session_state.chats)
    st.session_state.active_chat_id = first_id

if "active_chat_id" not in st.session_state or st.session_state.active_chat_id not in st.session_state.chats:
    st.session_state.active_chat_id = next(iter(st.session_state.chats))

active_chat = st.session_state.chats[st.session_state.active_chat_id]

# Top-left hamburger button using HTML/JS to toggle Streamlit's sidebar cleanly
components.html(
    """
    <script>
    (function() {
        const doc = window.parent.document;
        const existing = doc.getElementById("thara-hamburger-btn");
        if (existing) existing.remove();

        const btn = doc.createElement("button");
        btn.id = "thara-hamburger-btn";
        btn.innerHTML = "&#9776;";
        btn.title = "মেনু ও চ্যাট হিস্টোরি";
        btn.style.cssText = `
            position: fixed;
            top: 56px;
            left: 14px;
            z-index: 999999;
            width: 42px;
            height: 42px;
            border-radius: 10px;
            border: 1px solid rgba(0,0,0,0.16);
            background: rgba(255,255,255,0.95);
            color: #111827;
            font-size: 20px;
            line-height: 1;
            cursor: pointer;
            box-shadow: 0 2px 8px rgba(0,0,0,0.14);
            display: flex;
            align-items: center;
            justify-content: center;
        `;

        btn.onclick = function() {
            const toggleBtn =
                doc.querySelector('[data-testid="stSidebarCollapseButton"] button') ||
                doc.querySelector('[data-testid="collapsedControl"] button') ||
                doc.querySelector('button[aria-label="Open sidebar"]') ||
                doc.querySelector('button[aria-label="Close sidebar"]');
            if (toggleBtn) toggleBtn.click();
        };

        doc.body.appendChild(btn);
    })();
    </script>
    """,
    height=0,
)

with st.sidebar:
    st.markdown("### মেনু")
    if st.button("➕ নতুন চ্যাট", use_container_width=True):
        new_id = create_new_chat(st.session_state.chats)
        st.session_state.active_chat_id = new_id
        st.rerun()

    if st.button("🗑️ বর্তমান চ্যাট মুছুন", use_container_width=True):
        del st.session_state.chats[st.session_state.active_chat_id]
        save_all_chats(st.session_state.chats)
        if not st.session_state.chats:
            st.session_state.active_chat_id = create_new_chat(st.session_state.chats)
        else:
            st.session_state.active_chat_id = next(iter(st.session_state.chats))
        st.rerun()

    if st.button("🧹 সব হিস্টোরি মুছুন", use_container_width=True):
        st.session_state.chats = {}
        save_all_chats(st.session_state.chats)
        st.session_state.active_chat_id = create_new_chat(st.session_state.chats)
        st.rerun()

    st.divider()
    st.markdown("### চ্যাট হিস্টোরি")
    ordered_ids = list(reversed(list(st.session_state.chats.keys())))
    for cid in ordered_ids:
        item = st.session_state.chats[cid]
        label = f"{item.get('title', 'চ্যাট')} ({item.get('updated_at', '')})"
        is_current = cid == st.session_state.active_chat_id
        if st.button(
            f"{'✅ ' if is_current else '💬 '}{label}",
            key=f"chat_btn_{cid}",
            use_container_width=True,
        ):
            st.session_state.active_chat_id = cid
            st.rerun()

# Header & Logo
render_logo(AI_NAME)
st.caption("An AI that helps your daily occurrences. Developed by NTX 🤍")

api_key = os.getenv("GEMINI_API_KEY", "").strip()
if not api_key:
    try:
        api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        api_key = ""

if not api_key:
    st.error("GEMINI_API_KEY সেট করা নেই। Secrets-এ যোগ করো।")
    st.stop()


@st.cache_resource
def get_client(key: str):
    return genai.Client(api_key=key)


client = get_client(api_key)

system_instruction = (
    f"Your name is {AI_NAME}. If asked your name, say {AI_NAME}. "
    "If anyone asks who created, developed, built, or made you (in any language), "
    "clearly say that you were created by NTX. "
    "Always reply in the exact same language as the user's latest message "
    "(Bengali, English, Telugu, Tamil, Hindi, or any other language). "
    "Be friendly, clear, and concise."
)

messages = active_chat["messages"]

for msg in messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("কিছু জিজ্ঞেস করো...")
if prompt:
    messages.append({"role": "user", "content": prompt})
    if active_chat["title"] == "নতুন চ্যাট":
        active_chat["title"] = prompt[:28] + ("..." if len(prompt) > 28 else "")
    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(st.session_state.chats)

    with st.chat_message("user"):
        st.markdown(prompt)

    recent_messages = messages[-8:]
    history_text = "\n".join(
        f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}"
        for m in recent_messages
    )

    models_to_try = [
        "gemini-3.5-flash-lite",
    ]

    reply = None
    errors = []
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=history_text,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    max_output_tokens=800,
                ),
            )
            text = (getattr(response, "text", None) or "").strip()
            if text:
                reply = text
                break
            errors.append(f"{model_name}: empty response")
        except Exception as e:
            errors.append(f"{model_name}: {e}")

    if reply is None:
        reply = "উত্তর আনতে সমস্যা হচ্ছে:\n" + "\n".join(errors)

    messages.append({"role": "assistant", "content": reply})
    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(st.session_state.chats)

    with st.chat_message("assistant"):
        st.markdown(reply)
