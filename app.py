import json
import os
import re
import uuid
from datetime import datetime
import streamlit as st
from google import genai
from google.genai import types
from header import render_logo

AI_NAME = "Thara AI"
HISTORY_DIR = "chat_histories"

st.set_page_config(page_title=AI_NAME, page_icon="🤖", initial_sidebar_state="collapsed")

st.markdown(
    """
    <style>
    [data-testid="stSidebar"],
    [data-testid="collapsedControl"] {
        display: none !important;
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


def sanitize_user_id(raw_uid: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "", (raw_uid or "").strip())
    return cleaned[:32] or "guest"


def get_history_file(user_id: str) -> str:
    os.makedirs(HISTORY_DIR, exist_ok=True)
    return os.path.join(HISTORY_DIR, f"user_{sanitize_user_id(user_id)}.json")


def load_all_chats(user_id: str) -> dict:
    path = get_history_file(user_id)
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_all_chats(user_id: str, chats: dict) -> None:
    path = get_history_file(user_id)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chats, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def create_new_chat(user_id: str, chats: dict) -> str:
    chat_id = str(uuid.uuid4())[:8]
    chats[chat_id] = {
        "title": "নতুন চ্যাট",
        "updated_at": datetime.now().strftime("%d %b %H:%M"),
        "messages": [],
    }
    save_all_chats(user_id, chats)
    return chat_id


# Resolve per-user ID from query param or session
query_uid = st.query_params.get("uid", "")
if "user_id" not in st.session_state:
    st.session_state.user_id = sanitize_user_id(query_uid) if query_uid else "guest"

user_id = st.session_state.user_id
chats_key = f"chats_{user_id}"
active_key = f"active_chat_{user_id}"

if chats_key not in st.session_state:
    st.session_state[chats_key] = load_all_chats(user_id)

if not st.session_state[chats_key]:
    first_id = create_new_chat(user_id, st.session_state[chats_key])
    st.session_state[active_key] = first_id

if active_key not in st.session_state or st.session_state[active_key] not in st.session_state[chats_key]:
    st.session_state[active_key] = next(iter(st.session_state[chats_key]))


@st.dialog("মেনু ও চ্যাট হিস্টোরি")
def open_menu_dialog():
    current_uid = st.session_state.user_id
    st.caption(f"বর্তমান ইউজার আইডি: `{current_uid}`")

    new_uid_input = st.text_input("আলাদা ইউজার আইডি / কোড", value=current_uid)
    if st.button("ইউজার পরিবর্তন করো", use_container_width=True):
        safe_uid = sanitize_user_id(new_uid_input)
        st.session_state.user_id = safe_uid
        st.query_params["uid"] = safe_uid
        st.rerun()

    st.divider()

    cur_chats = st.session_state[f"chats_{current_uid}"]
    cur_active = st.session_state[f"active_chat_{current_uid}"]

    if st.button("➕ নতুন চ্যাট", use_container_width=True):
        new_id = create_new_chat(current_uid, cur_chats)
        st.session_state[f"active_chat_{current_uid}"] = new_id
        st.rerun()

    if st.button("🗑️ বর্তমান চ্যাট মুছুন", use_container_width=True):
        del cur_chats[cur_active]
        save_all_chats(current_uid, cur_chats)
        if not cur_chats:
            st.session_state[f"active_chat_{current_uid}"] = create_new_chat(current_uid, cur_chats)
        else:
            st.session_state[f"active_chat_{current_uid}"] = next(iter(cur_chats))
        st.rerun()

    if st.button("🧹 এই ইউজারের সব হিস্টোরি মুছুন", use_container_width=True):
        st.session_state[f"chats_{current_uid}"] = {}
        save_all_chats(current_uid, {})
        st.session_state[f"active_chat_{current_uid}"] = create_new_chat(
            current_uid, st.session_state[f"chats_{current_uid}"]
        )
        st.rerun()

    st.divider()
    st.markdown("**সংরক্ষিত চ্যাট হিস্টোরি**")
    ordered_ids = list(reversed(list(cur_chats.keys())))
    for cid in ordered_ids:
        item = cur_chats[cid]
        label = f"{item.get('title', 'চ্যাট')} ({item.get('updated_at', '')})"
        is_current = cid == cur_active
        if st.button(
            f"{'✅ ' if is_current else '💬 '}{label}",
            key=f"dialog_chat_{current_uid}_{cid}",
            use_container_width=True,
        ):
            st.session_state[f"active_chat_{current_uid}"] = cid
            st.rerun()


# Top bar: ⋮ on left, logo/title next to it
top_menu, top_header = st.columns([0.16, 0.84], vertical_alignment="center")
with top_menu:
    if st.button("⋮", key="open_menu_btn", help="মেনু ও হিস্টোরি"):
        open_menu_dialog()
with top_header:
    render_logo(AI_NAME)

st.caption("An AI that helps your daily occurrences. Developed by NTX 🤍")

active_chat = st.session_state[chats_key][st.session_state[active_key]]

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
    save_all_chats(user_id, st.session_state[chats_key])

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
    save_all_chats(user_id, st.session_state[chats_key])

    with st.chat_message("assistant"):
        st.markdown(reply)
