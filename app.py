import hashlib
import json
import os
import re
import secrets
import uuid
from datetime import datetime
from urllib.parse import urlencode

import requests
import streamlit as st
from google import genai
from google.genai import types
from header import render_logo

AI_NAME = "Thara AI"
CREATOR_NAME = "NTX"
HISTORY_DIR = "chat_histories"

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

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
    [data-testid="stChatMessageAvatarUser"] img,
    [data-testid="stChatMessageAvatarAssistant"] img {
        width: 36px !important;
        height: 36px !important;
        object-fit: cover !important;
        border-radius: 50% !important;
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


def get_oauth_config() -> dict:
    cfg = {}
    try:
        section = st.secrets.get("google_oauth", {})
        if section:
            cfg = dict(section)
    except Exception:
        cfg = {}

    return {
        "client_id": str(cfg.get("client_id") or os.getenv("GOOGLE_CLIENT_ID", "")).strip(),
        "client_secret": str(cfg.get("client_secret") or os.getenv("GOOGLE_CLIENT_SECRET", "")).strip(),
        "redirect_uri": str(cfg.get("redirect_uri") or os.getenv("GOOGLE_REDIRECT_URI", "")).strip().rstrip("/"),
    }


def email_to_google_key(email: str) -> str:
    normalized = (email or "").strip().lower()
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    return f"g_{digest}"


def sanitize_user_id(raw_uid: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "", (raw_uid or "").strip())
    return cleaned[:32] or "guest"


def get_history_file(user_key: str) -> str:
    os.makedirs(HISTORY_DIR, exist_ok=True)
    safe = sanitize_user_id(user_key)
    if user_key.startswith("g_"):
        return os.path.join(HISTORY_DIR, f"{safe}.json")
    return os.path.join(HISTORY_DIR, f"user_{safe}.json")


def load_all_chats(user_key: str) -> dict:
    path = get_history_file(user_key)
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_all_chats(user_key: str, chats: dict) -> None:
    path = get_history_file(user_key)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chats, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def create_new_chat(user_key: str, chats: dict) -> str:
    chat_id = str(uuid.uuid4())[:8]
    chats[chat_id] = {
        "title": "নতুন চ্যাট",
        "updated_at": datetime.now().strftime("%d %b %H:%M"),
        "messages": [],
    }
    save_all_chats(user_key, chats)
    return chat_id


def build_google_auth_url(oauth_cfg: dict, state: str) -> str:
    params = {
        "client_id": oauth_cfg["client_id"],
        "redirect_uri": oauth_cfg["redirect_uri"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_code_for_user(oauth_cfg: dict, code: str) -> dict:
    token_resp = requests.post(
        GOOGLE_TOKEN_URL,
        data={
            "code": code,
            "client_id": oauth_cfg["client_id"],
            "client_secret": oauth_cfg["client_secret"],
            "redirect_uri": oauth_cfg["redirect_uri"],
            "grant_type": "authorization_code",
        },
        timeout=20,
    )
    token_resp.raise_for_status()
    token_data = token_resp.json()
    access_token = token_data.get("access_token")
    if not access_token:
        raise RuntimeError("Google token exchange failed: access_token missing.")

    info_resp = requests.get(
        GOOGLE_USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20,
    )
    info_resp.raise_for_status()
    info = info_resp.json()
    if not info.get("email"):
        raise RuntimeError("Google userinfo failed: email missing.")
    return info


def logout_user() -> None:
    keys_to_clear = [k for k in st.session_state.keys() if k.startswith(("chats_", "active_chat_"))]
    for k in keys_to_clear:
        del st.session_state[k]
    st.session_state.pop("google_user", None)
    st.session_state.pop("oauth_state", None)
    st.query_params.clear()
    st.rerun()


def resolve_user_avatar(picture_url: str):
    url = (picture_url or "").strip()
    if url.startswith(("https://", "http://")):
        return url
    return "🧑"


# --- Google OAuth Gate ---
oauth_cfg = get_oauth_config()
if not (oauth_cfg["client_id"] and oauth_cfg["client_secret"] and oauth_cfg["redirect_uri"]):
    st.error("Google OAuth Secrets সেট করা নেই। `[google_oauth]`-এ `client_id`, `client_secret`, `redirect_uri` যোগ করো।")
    st.stop()

query_params = st.query_params
oauth_error = query_params.get("error", "")
auth_code = query_params.get("code", "")
returned_state = query_params.get("state", "")

if oauth_error:
    st.error(f"Google লগইন বাতিল বা ব্যর্থ হয়েছে: {oauth_error}")
    st.query_params.clear()

if auth_code and "google_user" not in st.session_state:
    expected_state = st.session_state.get("oauth_state")
    if expected_state and returned_state and returned_state != expected_state:
        st.error("OAuth state যাচাই করা যায়নি। আবার লগইন করো।")
        st.query_params.clear()
    else:
        try:
            with st.spinner("Google অ্যাকাউন্ট যাচাই হচ্ছে..."):
                user_info = exchange_code_for_user(oauth_cfg, auth_code)
            st.session_state["google_user"] = {
                "email": user_info.get("email", ""),
                "name": user_info.get("name") or user_info.get("email", ""),
                "picture": user_info.get("picture", ""),
            }
            st.session_state.pop("oauth_state", None)
            st.query_params.clear()
            st.rerun()
        except Exception as e:
            st.error(f"Google লগইন সম্পন্ন করা যায়নি: {e}")
            st.query_params.clear()

if "google_user" not in st.session_state:
    render_logo(AI_NAME)
    st.caption(f"An AI that helps your daily occurrences. Developed by {CREATOR_NAME} 🤍")
    st.divider()
    st.subheader("𝙻𝚘𝚐𝚒𝚗 𝚘𝚛 𝚂𝚒𝚐𝚗 𝚞𝚙")
    st.write("to keep you data private or safe please login with your google account 😊")
    oauth_state = st.session_state.setdefault("oauth_state", secrets.token_urlsafe(24))
    auth_url = build_google_auth_url(oauth_cfg, oauth_state)
    st.link_button("Continue with Google", auth_url, use_container_width=True)
    st.stop()

google_user = st.session_state["google_user"]
user_email = google_user["email"]
user_avatar = resolve_user_avatar(google_user.get("picture", ""))
ai_avatar = "🤖"
user_id = email_to_google_key(user_email)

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
    st.caption(f"লগইন করা আছে: `{google_user['name']}` ({user_email})")
    st.caption(f"ফাইল কি: `{user_id}`")

    if st.button("🚪 Logout", use_container_width=True):
        logout_user()

    st.divider()

    cur_chats = st.session_state[f"chats_{user_id}"]
    cur_active = st.session_state[f"active_chat_{user_id}"]

    if st.button("➕ নতুন চ্যাট", use_container_width=True):
        new_id = create_new_chat(user_id, cur_chats)
        st.session_state[f"active_chat_{user_id}"] = new_id
        st.rerun()

    if st.button("🗑️ বর্তমান চ্যাট মুছুন", use_container_width=True):
        del cur_chats[cur_active]
        save_all_chats(user_id, cur_chats)
        if not cur_chats:
            st.session_state[f"active_chat_{user_id}"] = create_new_chat(user_id, cur_chats)
        else:
            st.session_state[f"active_chat_{user_id}"] = next(iter(cur_chats))
        st.rerun()

    if st.button("🧹 এই ইউজারের সব হিস্টোরি মুছুন", use_container_width=True):
        st.session_state[f"chats_{user_id}"] = {}
        save_all_chats(user_id, {})
        st.session_state[f"active_chat_{user_id}"] = create_new_chat(
            user_id, st.session_state[f"chats_{user_id}"]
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
            key=f"dialog_chat_{user_id}_{cid}",
            use_container_width=True,
        ):
            st.session_state[f"active_chat_{user_id}"] = cid
            st.rerun()


# Top bar: ⋮ on left, logo/title next to it
top_menu, top_header = st.columns([0.16, 0.84], vertical_alignment="center")
with top_menu:
    if st.button("⋮", key="open_menu_btn", help="মেনু ও হিস্টোরি"):
        open_menu_dialog()
with top_header:
    render_logo(AI_NAME)

st.caption(f"An AI that helps your daily occurrences. Developed by {CREATOR_NAME} 🤍")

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
    f"Strict identity rules (NEVER break these in any language): "
    f"1. Your name is always written strictly in English as '{AI_NAME}'. "
    f"Even if the user asks in Bengali or any other language (e.g. 'তোমার নাম কি'), "
    f"never translate or transliterate '{AI_NAME}' into Bengali or any other script. "
    f"2. Your creator/developer/builder is always written strictly in English as '{CREATOR_NAME}'. "
    f"Even if the user asks in Bengali or any other language (e.g. 'তোমাকে কে নির্মাণ করেছে' or 'তোমার নির্মাতা কে'), "
    f"never translate or transliterate '{CREATOR_NAME}' into Bengali or any other script. "
    f"3. For all other conversational text, reply in the exact same language as the user's latest message "
    f"(Bengali, English, Telugu, Tamil, Hindi, or any other language). "
    f"Be friendly, clear, and concise."
)

messages = active_chat["messages"]

for msg in messages:
    role = msg["role"]
    avatar = user_avatar if role == "user" else ai_avatar
    with st.chat_message(role, avatar=avatar):
        st.markdown(msg["content"])

prompt = st.chat_input("কিছু জিজ্ঞেস করো...")
if prompt:
    messages.append({"role": "user", "content": prompt})
    if active_chat["title"] == "নতুন চ্যাট":
        active_chat["title"] = prompt[:28] + ("..." if len(prompt) > 28 else "")
    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(user_id, st.session_state[chats_key])

    with st.chat_message("user", avatar=user_avatar):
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

    with st.chat_message("assistant", avatar=ai_avatar):
        st.markdown(reply)
