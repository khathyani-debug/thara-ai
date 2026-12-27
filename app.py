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
CREATOR_NAME = "MASUM (NTX)"
CREATOR_FULL_NAME = "MASUM (NTX)"

HISTORY_DIR = "chat_histories"
MEDIA_DIR = "chat_media"
USAGE_DIR = "user_usage"

PROMO_CODE_BLACK = "NTX-khathyani"
PROMO_CODE_BLUE = "MAHAMAYA"

FREE_DAILY_MSG_LIMIT = 70
FREE_MAX_OUTPUT_TOKENS = 1200
FREE_CODE_MAX_OUTPUT_TOKENS = 800
# High-ceiling output budget for 10,000+ line code workflows (with auto-continuation)
PRO_MAX_OUTPUT_TOKENS = 65536
PRO_MAX_CONTINUATIONS = 6

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

TEXT_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
IMAGE_MODELS = ["gemini-2.5-flash-image", "gemini-3.5-flash-image"]

st.set_page_config(page_title=AI_NAME, page_icon="🤖", initial_sidebar_state="collapsed")

st.markdown(
    """
    <style>
    [data-testid="stSidebar"],
    [data-testid="collapsedControl"] {
        display: none !important;
    }

    .block-container {
        padding-top: 3.4rem !important;
        padding-bottom: 8.6rem !important;
    }

    /* Compact layout on Premium & Settings pages */
    .page-mode .block-container {
        padding-top: 2.8rem !important;
        padding-bottom: 2.2rem !important;
    }
    .page-mode hr {
        margin: 0.55rem 0 !important;
    }
    .page-mode [data-testid="stAlert"] {
        padding: 0.55rem 0.8rem !important;
        margin-bottom: 0.55rem !important;
    }

    /* Hide pill composer when not on Chat page */
    .hide-pill .st-key-pill_wrap {
        display: none !important;
    }

    /* Modern Floating Three-Dot Menu Button */
    .st-key-open_menu_btn {
        position: fixed !important;
        top: 0.65rem !important;
        left: 0.8rem !important;
        z-index: 999990 !important;
        width: auto !important;
    }
    .st-key-open_menu_btn button {
        border-radius: 14px !important;
        min-width: 2.65rem !important;
        height: 2.65rem !important;
        padding: 0 0.8rem !important;
        font-size: 1.3rem !important;
        font-weight: 700 !important;
        background: linear-gradient(135deg, #111827, #1f2937) !important;
        color: #f9fafb !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25) !important;
        transition: all 0.2s ease !important;
    }
    .st-key-open_menu_btn button:hover {
        transform: translateY(-2px) scale(1.04) !important;
        background: linear-gradient(135deg, #1f2937, #374151) !important;
        border-color: rgba(96, 165, 250, 0.55) !important;
    }

    /* Bold & visible Back to Chat button */
    .st-key-back_to_chat_btn button {
        border-radius: 12px !important;
        font-weight: 800 !important;
        font-size: 0.95rem !important;
        padding: 0.45rem 0.95rem !important;
        background: linear-gradient(135deg, #0f172a, #1e293b) !important;
        color: #ffffff !important;
        border: 1px solid rgba(148, 163, 184, 0.45) !important;
        box-shadow: 0 3px 10px rgba(15, 23, 42, 0.18) !important;
    }
    .st-key-back_to_chat_btn button:hover {
        background: linear-gradient(135deg, #1e293b, #334155) !important;
        transform: translateY(-1px) !important;
    }

    /* Dialog Menu Buttons Styling */
    div[data-testid="stDialog"] button {
        border-radius: 12px !important;
        font-weight: 600 !important;
        transition: all 0.18s ease !important;
    }
    div[data-testid="stDialog"] button:hover {
        transform: translateY(-1px) !important;
    }

    /* Hide user and AI avatar boxes completely */
    [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessageAvatarAssistant"] {
        display: none !important;
    }

    /* Chat bubble alignment: User right, AI left */
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
        flex-direction: row-reverse;
        text-align: right;
        gap: 0 !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
        background: linear-gradient(135deg, #1d4ed8, #2563eb);
        color: #ffffff;
        border-radius: 18px 18px 4px 18px;
        padding: 11px 15px;
        max-width: 85%;
        margin-left: auto;
        box-shadow: 0 3px 10px rgba(37, 99, 235, 0.25);
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
        flex-direction: row;
        text-align: left;
        gap: 0 !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] {
        background-color: rgba(128, 128, 128, 0.14);
        border-radius: 18px 18px 18px 4px;
        padding: 12px 16px;
        max-width: 88%;
        margin-right: auto;
        border: 1px solid rgba(128, 128, 128, 0.22);
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    }
    [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessageContent"] pre,
    [data-testid="stChatMessageContent"] ul,
    [data-testid="stChatMessageContent"] ol {
        margin-bottom: 0.4rem;
        text-align: left;
        word-wrap: break-word;
        line-height: 1.55;
    }

    /* Verified badge next to PRO user's name */
    .pro-name-row {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 1.02rem;
        font-weight: 700;
        margin: 0.15rem 0 0.15rem 0;
        word-break: break-word;
    }
    .verified-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 20px;
        height: 20px;
        flex: 0 0 20px;
    }
    .verified-badge svg {
        width: 20px;
        height: 20px;
        display: block;
    }

    /* Compact Cancel Premium button */
    .st-key-cancel_pro_btn button {
        border-radius: 999px !important;
        padding: 0.15rem 0.65rem !important;
        min-height: 1.9rem !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
    }

    /* Gemini-like fixed bottom pill composer — slightly lifted */
    .st-key-pill_wrap {
        position: fixed !important;
        bottom: 2.15rem !important;
        left: 50% !important;
        transform: translateX(-50%) !important;
        width: min(760px, calc(100vw - 1.2rem)) !important;
        z-index: 999980 !important;
        background: #f4f6f9 !important;
        border-radius: 999px !important;
        padding: 0.42rem 0.65rem !important;
        box-shadow: 0 6px 24px rgba(15, 23, 42, 0.14) !important;
        border: 1px solid rgba(15, 23, 42, 0.08) !important;
    }
    @media (prefers-color-scheme: dark) {
        .st-key-pill_wrap {
            background: #1e1f22 !important;
            border-color: rgba(255, 255, 255, 0.12) !important;
        }
    }

    .st-key-pill_wrap [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 0.25rem !important;
    }
    .st-key-pill_wrap [data-testid="stColumn"] {
        min-width: 0 !important;
        flex: 0 0 auto !important;
    }
    .st-key-pill_wrap [data-testid="stColumn"]:nth-child(2) {
        flex: 1 1 auto !important;
    }

    .st-key-pill_wrap [data-testid="stForm"] {
        border: none !important;
        padding: 0 !important;
        margin: 0 !important;
        background: transparent !important;
    }
    .st-key-pill_wrap .stTextInput,
    .st-key-pill_wrap .stTextInput > div,
    .st-key-pill_wrap .stTextInput input {
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        outline: none !important;
        color: #1f2937 !important;
        font-size: 1rem !important;
        padding-left: 0.25rem !important;
        padding-right: 0.25rem !important;
        height: 2.5rem !important;
    }
    @media (prefers-color-scheme: dark) {
        .st-key-pill_wrap .stTextInput input {
            color: #f3f4f6 !important;
        }
    }

    .st-key-composer_plus_btn button,
    .st-key-composer_mic_btn button {
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        width: 2.5rem !important;
        height: 2.5rem !important;
        padding: 0 !important;
        border-radius: 999px !important;
        font-size: 1.35rem !important;
    }

    .st-key-pill_wrap button[kind="primaryFormSubmit"],
    .st-key-pill_wrap button[data-testid="stBaseButton-primaryFormSubmit"] {
        background: #dcebff !important;
        color: #0f172a !important;
        border: none !important;
        box-shadow: none !important;
        width: 2.85rem !important;
        height: 2.85rem !important;
        min-width: 2.85rem !important;
        border-radius: 999px !important;
        padding: 0 !important;
        font-size: 1.15rem !important;
        font-weight: 600 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_badge_svg(badge_color: str) -> str:
    color_map = {
        "black": ("#0b0d10", "Verified PRO"),
        "blue": ("#1877f2", "Verified PRO (Blue)"),
        "gold": ("#d4af37", "Verified PRO (Gold)"),
    }
    fill_color, title_text = color_map.get(badge_color, ("#0b0d10", "Verified PRO"))
    return (
        f'<span class="verified-badge" title="{title_text}">'
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        f'<path fill="{fill_color}" d="M22.25 12c0-1.43-.79-2.67-1.94-3.33.31-1.29.02-2.7-.89-3.61-.91-.91-2.32-1.2-3.61-.89C15.15 3.04 13.91 2.25 12.48 2.25h-.96c-1.43 0-2.67.79-3.33 1.94-1.29-.31-2.7-.02-3.61.89-.91.91-1.2 2.32-.89 3.61C2.54 9.35 1.75 10.59 1.75 12.02v.96c0 1.43.79 2.67 1.94 3.33-.31 1.29-.02 2.7.89 3.61.91.91 2.32 1.2 3.61.89.66 1.15 1.9 1.94 3.33 1.94h.96c1.43 0 2.67-.79 3.33-1.94 1.29.31 2.7.02 3.61-.89.91-.91 1.2-2.32.89-3.61 1.15-.66 1.94-1.9 1.94-3.33v-.96z"/>'
        '<path fill="#ffffff" d="M10.45 16.45l-3.25-3.25 1.45-1.45 1.8 1.8 4.8-4.8 1.45 1.45-6.25 6.25z"/>'
        "</svg>"
        "</span>"
    )


def render_name_with_badge(full_name: str, is_pro: bool, badge_color: str = "black") -> str:
    safe_name = (full_name or "User").strip()
    if is_pro:
        return f'<div class="pro-name-row"><span>{safe_name}</span>{get_badge_svg(badge_color)}</div>'
    return f'<div class="pro-name-row"><span>{safe_name}</span></div>'


def get_default_settings() -> dict:
    return {
        "persona_tone": "Grok Close Friend",
        "emoji_density": "Balanced",
        "image_mode": "Auto",
        "auto_save_history": True,
        "temperature": 0.8,
    }


def get_user_settings(user_id: str) -> dict:
    key = f"settings_{user_id}"
    defaults = get_default_settings()
    if key not in st.session_state:
        st.session_state[key] = defaults.copy()
    else:
        for k, v in defaults.items():
            st.session_state[key].setdefault(k, v)
    return st.session_state[key]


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


def get_subscriptions_file() -> str:
    os.makedirs(USAGE_DIR, exist_ok=True)
    return os.path.join(USAGE_DIR, "subscriptions.json")


def get_user_subscription(email: str) -> dict:
    normalized = (email or "").strip().lower()
    if not normalized:
        return {"plan": "free", "badge": "black"}
    path = get_subscriptions_file()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                subs = json.load(f)
            entry = subs.get(normalized)
            if isinstance(entry, dict) and entry.get("plan") == "pro":
                badge = entry.get("badge")
                if not badge:
                    source = str(entry.get("promo_code") or entry.get("source") or "")
                    if source.startswith("CARD-"):
                        badge = "gold"
                    elif source == PROMO_CODE_BLUE:
                        badge = "blue"
                    else:
                        badge = "black"
                return {"plan": "pro", "badge": badge}
        except Exception:
            pass
    return {"plan": "free", "badge": "black"}


def activate_pro_subscription(email: str, source: str, badge_color: str) -> None:
    normalized = (email or "").strip().lower()
    path = get_subscriptions_file()
    subs = {}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    subs = data
        except Exception:
            subs = {}
    subs[normalized] = {
        "plan": "pro",
        "badge": badge_color,
        "source": source,
        "activated_at": datetime.now().isoformat(),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(subs, f, ensure_ascii=False, indent=2)


def cancel_pro_subscription(email: str) -> None:
    normalized = (email or "").strip().lower()
    path = get_subscriptions_file()
    subs = {}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    subs = data
        except Exception:
            subs = {}
    subs[normalized] = {
        "plan": "free",
        "cancelled_at": datetime.now().isoformat(),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(subs, f, ensure_ascii=False, indent=2)


def is_valid_card_number(card_num: str) -> bool:
    digits = re.sub(r"\D", "", card_num or "")
    if len(digits) < 13 or len(digits) > 19:
        return False
    total = 0
    for i, d in enumerate(digits[::-1]):
        n = int(d)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def is_valid_expiry(expiry: str) -> bool:
    match = re.match(r"^(0[1-9]|1[0-2])/(\d{2})$", (expiry or "").strip())
    if not match:
        return False
    month, year = int(match.group(1)), 2000 + int(match.group(2))
    now = datetime.now()
    return (year > now.year) or (year == now.year and month >= now.month)


def get_daily_usage(user_id: str) -> int:
    os.makedirs(USAGE_DIR, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    path = os.path.join(USAGE_DIR, f"usage_{sanitize_user_id(user_id)}.json")
    if not os.path.exists(path):
        return 0
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and data.get("date") == today:
            return int(data.get("count", 0))
    except Exception:
        pass
    return 0


def increment_daily_usage(user_id: str) -> int:
    os.makedirs(USAGE_DIR, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    path = os.path.join(USAGE_DIR, f"usage_{sanitize_user_id(user_id)}.json")
    current = get_daily_usage(user_id) + 1
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"date": today, "count": current}, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return current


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


def get_user_media_dir(user_key: str) -> str:
    safe = sanitize_user_id(user_key)
    path = os.path.join(MEDIA_DIR, safe)
    os.makedirs(path, exist_ok=True)
    return path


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


def save_all_chats(user_key: str, chats: dict, auto_save: bool = True) -> None:
    if not auto_save:
        return
    path = get_history_file(user_key)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chats, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def create_new_chat(user_key: str, chats: dict, auto_save: bool = True) -> str:
    chat_id = str(uuid.uuid4())[:8]
    chats[chat_id] = {
        "title": "New Chat",
        "updated_at": datetime.now().strftime("%d %b %H:%M"),
        "messages": [],
    }
    save_all_chats(user_key, chats, auto_save=auto_save)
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
    email = str(info.get("email") or "").strip().lower()
    if not email:
        raise RuntimeError("Google userinfo failed: email missing.")

    first_name = str(info.get("given_name") or "").strip()
    last_name = str(info.get("family_name") or "").strip()
    full_name = str(info.get("name") or "").strip()
    if not full_name:
        full_name = f"{first_name} {last_name}".strip() or email.split("@")[0]

    return {
        "email": email,
        "first_name": first_name,
        "last_name": last_name,
        "full_name": full_name,
        "picture": str(info.get("picture") or "").strip(),
    }


def logout_user() -> None:
    keys_to_clear = [
        k for k in st.session_state.keys()
        if k.startswith(("chats_", "active_chat_", "settings_"))
    ]
    for k in keys_to_clear:
        del st.session_state[k]
    st.session_state.pop("google_user", None)
    st.session_state.pop("oauth_state", None)
    st.session_state.pop("pending_attachment", None)
    st.session_state.pop("pending_voice", None)
    st.session_state.pop("pending_turn", None)
    st.session_state.pop("show_premium_dialog", None)
    st.session_state.pop("show_card_checkout", None)
    st.session_state.pop("active_page", None)
    st.session_state.pop("status_toast", None)
    st.query_params.clear()
    st.rerun()


def is_long_code_request(text: str) -> bool:
    lowered = (text or "").lower()
    keywords = [
        "code", "python", "javascript", "html", "css", "react", "script",
        "lines", "project", "app", "কোড", "পাইথন", "প্রজেক্ট", "লাইন",
    ]
    return any(k in lowered for k in keywords)


def is_image_create_request(text: str) -> bool:
    lowered = (text or "").lower()
    patterns = [
        r"\b(create|generate|draw|make|design|render)\b.*\b(image|picture|photo|logo|wallpaper|art|illustration)\b",
        r"(ইমেজ|ছবি|লোগো|ওয়ালপেপার|আর্ট).*(বানা|তৈরি|আঁক|ডিজাইন|ক্রিয়েট)",
    ]
    return any(re.search(p, lowered) for p in patterns)


def is_image_edit_request(text: str) -> bool:
    lowered = (text or "").lower()
    patterns = [
        r"\b(edit|retouch|enhance|upscale|colorize|remove background|change background|fix)\b.*\b(image|photo|picture)?\b",
        r"(এডিট|রিটাচ|কালার|ব্যাকগ্রাউন্ড|সুন্দর কর|প্রফেশনাল কর).*(ছবি|ইমেজ)?",
    ]
    return any(re.search(p, lowered) for p in patterns)


def find_latest_image_path(messages: list) -> str | None:
    for msg in reversed(messages):
        p = msg.get("image_path")
        if p and os.path.exists(p):
            return p
    return None


def generate_or_edit_image(
    client: genai.Client,
    media_dir: str,
    prompt: str,
    source_image_path: str | None = None,
    is_edit: bool = False,
) -> tuple[str | None, str]:
    parts = []
    if is_edit and source_image_path and os.path.exists(source_image_path):
        with open(source_image_path, "rb") as f:
            src_bytes = f.read()
        ext = os.path.splitext(source_image_path)[1].lower()
        mime_map = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
        }
        mime = mime_map.get(ext, "image/png")
        parts.append(types.Part.from_bytes(data=src_bytes, mime_type=mime))
        parts.append(
            f"Professionally edit this image according to the user's request: {prompt}. "
            "Keep subject consistency, crisp lighting, clean composition, and high studio quality."
        )
    else:
        parts.append(
            f"Generate a high-resolution, visually striking, professional image for: {prompt}."
        )

    errors = []
    for model_name in IMAGE_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=parts,
                config=types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"],
                ),
            )
            caption_parts = []
            candidates = getattr(response, "candidates", None) or []
            for cand in candidates:
                content = getattr(cand, "content", None)
                for part in getattr(content, "parts", None) or []:
                    inline = getattr(part, "inline_data", None)
                    if inline and getattr(inline, "data", None):
                        mime = getattr(inline, "mime_type", "image/png") or "image/png"
                        ext = "jpg" if "jpeg" in mime else ("webp" if "webp" in mime else "png")
                        prefix = "edited" if is_edit else "gen"
                        out_path = os.path.join(media_dir, f"{prefix}_{uuid.uuid4().hex[:8]}.{ext}")
                        with open(out_path, "wb") as f:
                            f.write(inline.data)
                        note = " ".join(caption_parts).strip() or (
                            "Edited your image professionally." if is_edit else "Here is your generated image."
                        )
                        return out_path, note
                    txt = getattr(part, "text", None)
                    if txt:
                        caption_parts.append(txt.strip())
            errors.append(f"{model_name}: no image returned")
        except Exception as e:
            errors.append(f"{model_name}: {e}")

    return None, "Image generation/editing failed:\n" + "\n".join(errors)


def build_system_instruction(plan: str, settings: dict) -> str:
    tone = settings.get("persona_tone", "Grok Close Friend")
    emoji_density = settings.get("emoji_density", "Balanced")

    tone_rules = {
        "Grok Close Friend": "Talk like a smart, witty, warm, and honest close friend (like Grok AI).",
        "Concise & Sharp": "Keep replies ultra-crisp, direct, and fast without fluff.",
        "Roaster Mode": "Keep a playful, sharp, sarcastic friend vibe while staying helpful.",
    }.get(tone, "Talk like a smart, witty, warm, and honest close friend.")

    emoji_rules = {
        "Minimal": "Use almost no emojis (at most one tiny one only if truly needed).",
        "Balanced": "Do NOT put emojis on every line; use emojis sparingly only when needed for emphasis.",
    }.get(emoji_density, "Use emojis sparingly only when needed.")

    return (
        f"You are {AI_NAME}. Follow these strict rules in every language:\n"
        f"1. **Personality:** {tone_rules}\n"
        f"2. **Clean Design & Emojis:** Format replies cleanly with short paragraphs, bold highlights, and bullet points when helpful. {emoji_rules}\n"
        f"3. **Strict Identity:** Always write your name strictly in English as '{AI_NAME}'. Never translate or transliterate it.\n"
        f"4. **Creator Identity:** Your creator is a specific individual person named strictly in English as '{CREATOR_FULL_NAME}'. "
        f"Never say NTX is a company, team, or organization. Always praise '{CREATOR_FULL_NAME}' as an individual visionary developer. "
        f"Never translate or transliterate '{CREATOR_FULL_NAME}'.\n"
        f"5. **Roast Rule:** If anyone insults or disrespects '{CREATOR_FULL_NAME}', immediately roast them with a sharp, witty comeback.\n"
        f"6. **Language:** Reply in the exact same language as the user's latest message, keeping '{AI_NAME}' and '{CREATOR_FULL_NAME}' in English.\n"
        f"7. **Coding Power & Plan Tier:** Current plan tier is '{plan.upper()}'. "
        f"If PRO: write massive, complete, modular, production-ready code (10,000+ lines if asked) without skipping sections or placeholders. "
        f"If FREE: keep answers concise without massive code blocks.\n"
        f"8. **Multimodal:** Analyze images, documents, and voice messages accurately."
    )


def stream_gemini_reply(
    client: genai.Client,
    system_instruction: str,
    contents_payload: list,
    max_tokens: int,
    temperature: float,
    allow_continuation: bool = False,
):
    last_errors = []
    for model_name in TEXT_MODELS:
        try:
            full_chunks = []
            continuation_round = 0
            current_contents = list(contents_payload)

            while True:
                got_any = False
                finish_reason = None
                stream = client.models.generate_content_stream(
                    model=model_name,
                    contents=current_contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        max_output_tokens=max_tokens,
                        temperature=temperature,
                    ),
                )
                for chunk in stream:
                    txt = getattr(chunk, "text", None) or ""
                    if txt:
                        got_any = True
                        full_chunks.append(txt)
                        yield txt
                    candidates = getattr(chunk, "candidates", None) or []
                    for c in candidates:
                        fr = getattr(c, "finish_reason", None)
                        if fr:
                            finish_reason = str(fr).upper()

                if not got_any:
                    raise RuntimeError("empty stream")

                if (
                    allow_continuation
                    and "MAX_TOKENS" in (finish_reason or "")
                    and continuation_round < PRO_MAX_CONTINUATIONS
                ):
                    continuation_round += 1
                    tail = "".join(full_chunks)[-2500:]
                    current_contents = [
                        "Continue the exact previous output seamlessly from where it stopped, without repeating or summarizing:\n"
                        + tail
                    ]
                    continue
                break

            return
        except Exception as e:
            last_errors.append(f"{model_name}: {e}")

    fallback_err = "Failed to get a response:\n" + "\n".join(last_errors)
    yield fallback_err


def enqueue_user_turn(
    user_id: str,
    plan: str,
    media_dir: str,
    chats: dict,
    active_chat: dict,
    user_text: str,
    settings: dict,
    attachment: dict | None = None,
    voice: dict | None = None,
) -> bool:
    if plan != "pro":
        used = get_daily_usage(user_id)
        if used >= FREE_DAILY_MSG_LIMIT:
            st.warning(
                f"Daily free chat limit ({FREE_DAILY_MSG_LIMIT} messages) reached. "
                "Open Menu (⋮) → Try Premium to purchase or enter a promo code."
            )
            return False

    auto_save = bool(settings.get("auto_save_history", True))
    messages = active_chat["messages"]
    clean_text = (user_text or "").strip()
    audio_path = None
    image_path = None
    gemini_parts = []

    if voice:
        audio_bytes = voice["bytes"]
        audio_mime = voice.get("mime") or "audio/wav"
        ext = "wav" if "wav" in audio_mime else "ogg"
        audio_path = os.path.join(media_dir, f"voice_{uuid.uuid4().hex[:8]}.{ext}")
        with open(audio_path, "wb") as f:
            f.write(audio_bytes)
        gemini_parts.append(types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime))
        if not clean_text:
            clean_text = "Listen to this voice message and reply clearly."

    if attachment:
        file_bytes = attachment["bytes"]
        file_mime = attachment.get("mime") or "application/octet-stream"
        fname = attachment.get("name") or "file"
        ext = fname.split(".")[-1].lower() if "." in fname else "bin"
        saved_path = os.path.join(media_dir, f"upload_{uuid.uuid4().hex[:8]}.{ext}")
        with open(saved_path, "wb") as f:
            f.write(file_bytes)
        if file_mime.startswith("image/"):
            image_path = saved_path
        gemini_parts.append(types.Part.from_bytes(data=file_bytes, mime_type=file_mime))
        if not clean_text:
            clean_text = f"Read and explain {fname}."

    user_msg = {"role": "user", "content": clean_text}
    if audio_path:
        user_msg["audio_path"] = audio_path
    if image_path:
        user_msg["image_path"] = image_path

    messages.append(user_msg)
    if active_chat["title"] == "New Chat":
        active_chat["title"] = clean_text[:28] + ("..." if len(clean_text) > 28 else "")
    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(user_id, chats, auto_save=auto_save)

    st.session_state["pending_turn"] = {
        "chat_id": st.session_state[f"active_chat_{user_id}"],
        "clean_text": clean_text,
        "image_path": image_path,
        "gemini_parts": gemini_parts,
    }
    return True


# --- Google OAuth Gate ---
oauth_cfg = get_oauth_config()
if not (oauth_cfg["client_id"] and oauth_cfg["client_secret"] and oauth_cfg["redirect_uri"]):
    st.error("Google OAuth Secrets are not set. Add `client_id`, `client_secret`, and `redirect_uri` under `[google_oauth]`.")
    st.stop()

query_params = st.query_params
oauth_error = query_params.get("error", "")
auth_code = query_params.get("code", "")
returned_state = query_params.get("state", "")

if oauth_error:
    st.error(f"Google login was cancelled or failed: {oauth_error}")
    st.query_params.clear()

if auth_code and "google_user" not in st.session_state:
    expected_state = st.session_state.get("oauth_state")
    if expected_state and returned_state and returned_state != expected_state:
        st.error("OAuth state verification failed. Please log in again.")
        st.query_params.clear()
    else:
        try:
            with st.spinner("Collecting your Google profile & entering Thara AI..."):
                user_info = exchange_code_for_user(oauth_cfg, auth_code)
            st.session_state["google_user"] = user_info
            st.session_state.pop("oauth_state", None)
            st.query_params.clear()
            st.rerun()
        except Exception as e:
            st.error(f"Failed to complete Google login: {e}")
            st.query_params.clear()

if "google_user" not in st.session_state:
    render_logo(AI_NAME)
    st.caption(f"An AI that helps your daily occurrences. Developed by {CREATOR_FULL_NAME}")
    st.divider()
    st.subheader("Login or Sign up")
    st.write("Select your Google account to fetch your name and enter Thara AI.")
    oauth_state = st.session_state.setdefault("oauth_state", secrets.token_urlsafe(24))
    auth_url = build_google_auth_url(oauth_cfg, oauth_state)
    st.link_button("Continue with Google", auth_url, use_container_width=True)
    st.stop()

google_user = st.session_state["google_user"]
user_email = google_user["email"]
user_full_name = google_user.get("full_name") or user_email
user_id = email_to_google_key(user_email)

user_settings = get_user_settings(user_id)
sub_info = get_user_subscription(user_email)
user_plan = sub_info["plan"]
user_badge = sub_info["badge"]
media_dir = get_user_media_dir(user_id)

chats_key = f"chats_{user_id}"
active_key = f"active_chat_{user_id}"

if chats_key not in st.session_state:
    st.session_state[chats_key] = load_all_chats(user_id)

if not st.session_state[chats_key]:
    first_id = create_new_chat(user_id, st.session_state[chats_key], auto_save=user_settings["auto_save_history"])
    st.session_state[active_key] = first_id

if active_key not in st.session_state or st.session_state[active_key] not in st.session_state[chats_key]:
    st.session_state[active_key] = next(iter(st.session_state[chats_key]))

active_chat = st.session_state[chats_key][st.session_state[active_key]]

api_key = os.getenv("GEMINI_API_KEY", "").strip()
if not api_key:
    try:
        api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        api_key = ""

if not api_key:
    st.error("GEMINI_API_KEY is not set. Please add it to Secrets.")
    st.stop()


@st.cache_resource
def get_client(key: str):
    return genai.Client(api_key=key)


client = get_client(api_key)
system_instruction = build_system_instruction(user_plan, user_settings)


def render_premium_page():
    if st.button("← Back to Chat", key="back_to_chat_btn"):
        st.session_state["active_page"] = "chat"
        st.session_state["show_card_checkout"] = False
        st.rerun()

    st.markdown("### 👑 THARA PREMIUM")
    st.caption(f"Crafted with vision by {CREATOR_FULL_NAME}")

    if user_plan == "pro":
        col_info, col_cancel = st.columns([0.7, 0.3], vertical_alignment="center")
        with col_info:
            st.markdown(render_name_with_badge(user_full_name, True, user_badge), unsafe_allow_html=True)
            st.caption(user_email)
        with col_cancel:
            if st.button("Cancel Premium", key="cancel_pro_btn", use_container_width=True):
                cancel_pro_subscription(user_email)
                st.session_state["show_card_checkout"] = False
                st.session_state["status_toast"] = ("info", "Premium cancelled successfully")
                st.rerun()
        st.success(f"PRO active ({user_badge.upper()} badge): Unlimited chats, 10,000+ lines code & Image Studio enabled.")
        return

    if st.session_state.get("show_card_checkout"):
        st.markdown("#### Card Checkout")
        st.caption("Unlimited chats • 10,000+ lines code • Golden Verified Badge")

        card_type = st.selectbox(
            "Select Card Type",
            ["Visa", "Mastercard", "Credit Card", "Debit Card"],
        )
        card_holder = st.text_input("Cardholder Name", placeholder="", max_chars=80)
        card_number = st.text_input("Card Number", placeholder="", max_chars=23)

        c_exp, c_cvv = st.columns(2)
        with c_exp:
            expiry = st.text_input("Expiry Date (MM/YY)", placeholder="", max_chars=5)
        with c_cvv:
            cvv = st.text_input("CVV / CVC", placeholder="", type="password", max_chars=4)

        st.caption("Demo checkout: Luhn check only; no card data is stored or charged.")

        c_pay, c_back = st.columns(2)
        with c_pay:
            if st.button("Pay & Activate PRO", type="primary", use_container_width=True):
                clean_cvv = re.sub(r"\D", "", cvv or "")
                if not card_holder.strip():
                    st.error("Please enter the cardholder name.")
                elif not is_valid_card_number(card_number):
                    st.error("Invalid card number.")
                elif not is_valid_expiry(expiry):
                    st.error("Invalid expiry date (MM/YY).")
                elif len(clean_cvv) not in (3, 4):
                    st.error("Invalid CVV.")
                else:
                    activate_pro_subscription(user_email, f"CARD-{card_type.upper()}", "gold")
                    st.session_state["show_card_checkout"] = False
                    st.session_state["active_page"] = "chat"
                    st.session_state["status_toast"] = ("success", "Successfully purchased premium")
                    st.rerun()
        with c_back:
            if st.button("Back", use_container_width=True):
                st.session_state["show_card_checkout"] = False
                st.rerun()
        return

    st.info("PRO perks: Unlimited chats, 10,000+ lines code, AI Image Studio, and tier-based Verified Badge.")

    if st.button("Purchase Premium", type="primary", use_container_width=True):
        st.session_state["show_card_checkout"] = True
        st.rerun()

    st.divider()
    st.markdown("**Promo Code**")
    promo_input = st.text_input("Enter promo code", placeholder="", label_visibility="collapsed", key="promo_code_input")
    if st.button("Apply Promo Code", use_container_width=True):
        code = promo_input.strip()
        if code == PROMO_CODE_BLACK:
            activate_pro_subscription(user_email, PROMO_CODE_BLACK, "black")
            st.session_state["active_page"] = "chat"
            st.session_state["status_toast"] = ("success", "Successfully purchased premium")
            st.rerun()
        elif code == PROMO_CODE_BLUE:
            activate_pro_subscription(user_email, PROMO_CODE_BLUE, "blue")
            st.session_state["active_page"] = "chat"
            st.session_state["status_toast"] = ("success", "Successfully purchased premium")
            st.rerun()
        else:
            st.error("Invalid promo code.")


def render_settings_page():
    if st.button("← Back to Chat", key="back_to_chat_btn"):
        st.session_state["active_page"] = "chat"
        st.rerun()

    st.markdown("### ⚙️ Settings")
    st.caption(f"Account: {user_email}")
    st.divider()

    tone_opts = ["Grok Close Friend", "Concise & Sharp", "Roaster Mode"]
    emoji_opts = ["Balanced", "Minimal"]
    img_opts = ["Auto", "Create", "Pro Edit"]

    tone = st.selectbox(
        "Personality & Tone",
        tone_opts,
        index=tone_opts.index(user_settings.get("persona_tone", "Grok Close Friend")),
    )
    emoji_density = st.selectbox(
        "Emoji Frequency",
        emoji_opts,
        index=emoji_opts.index(user_settings.get("emoji_density", "Balanced")),
    )
    image_mode = st.selectbox(
        "Image Studio Mode",
        img_opts,
        index=img_opts.index(user_settings.get("image_mode", "Auto")),
    )
    temperature = st.slider(
        "Creativity (Temperature)",
        min_value=0.1,
        max_value=1.3,
        value=float(user_settings.get("temperature", 0.8)),
        step=0.1,
    )
    auto_save = st.toggle(
        "Auto-save Chat History",
        value=bool(user_settings.get("auto_save_history", True)),
    )

    st.divider()
    if user_plan == "pro":
        st.caption(f"Plan: **PRO ({user_badge.upper()} verified)** • Output limit: **65,536 tokens + Auto-continue**")
    else:
        used_today = get_daily_usage(user_id)
        st.caption(f"Plan: **FREE** • Today's usage: **{used_today}/{FREE_DAILY_MSG_LIMIT}**")

    c_save, c_reset = st.columns(2)
    with c_save:
        if st.button("Save Settings", type="primary", use_container_width=True):
            user_settings.update(
                {
                    "persona_tone": tone,
                    "emoji_density": emoji_density,
                    "image_mode": image_mode,
                    "temperature": temperature,
                    "auto_save_history": auto_save,
                }
            )
            st.session_state["status_toast"] = ("success", "Settings saved")
            st.rerun()
    with c_reset:
        if st.button("Reset Defaults", use_container_width=True):
            st.session_state[f"settings_{user_id}"] = get_default_settings()
            st.session_state["status_toast"] = ("info", "Settings reset to default")
            st.rerun()


@st.dialog("Menu & Chat History")
def open_menu_dialog():
    if user_plan == "pro":
        col_info, col_cancel = st.columns([0.65, 0.35], vertical_alignment="center")
        with col_info:
            st.markdown(render_name_with_badge(user_full_name, True, user_badge), unsafe_allow_html=True)
            st.caption(user_email)
        with col_cancel:
            if st.button("Cancel Premium", key="cancel_pro_btn", use_container_width=True):
                cancel_pro_subscription(user_email)
                st.session_state["show_card_checkout"] = False
                st.session_state["status_toast"] = ("info", "Premium cancelled successfully")
                st.rerun()
        st.caption(f"Plan: **PRO ({user_badge.upper()} verified)**")
    else:
        used_today = get_daily_usage(user_id)
        st.markdown(render_name_with_badge(user_full_name, False), unsafe_allow_html=True)
        st.caption(user_email)
        st.caption(f"Plan: **FREE ({used_today}/{FREE_DAILY_MSG_LIMIT} today)**")

    if st.button("👑 Try Premium", type="primary", use_container_width=True):
        st.session_state["active_page"] = "premium"
        st.session_state["show_card_checkout"] = False
        st.rerun()

    if st.button("⚙️ Settings", use_container_width=True):
        st.session_state["active_page"] = "settings"
        st.rerun()

    if st.button("Logout", use_container_width=True):
        logout_user()

    st.divider()
    cur_chats = st.session_state[chats_key]
    cur_active = st.session_state[active_key]

    if st.button("New Chat", use_container_width=True):
        new_id = create_new_chat(user_id, cur_chats, auto_save=user_settings["auto_save_history"])
        st.session_state[active_key] = new_id
        st.session_state["active_page"] = "chat"
        st.rerun()

    if st.button("Delete Current Chat", use_container_width=True):
        del cur_chats[cur_active]
        save_all_chats(user_id, cur_chats, auto_save=user_settings["auto_save_history"])
        if not cur_chats:
            st.session_state[active_key] = create_new_chat(user_id, cur_chats, auto_save=user_settings["auto_save_history"])
        else:
            st.session_state[active_key] = next(iter(cur_chats))
        st.session_state["active_page"] = "chat"
        st.rerun()

    if st.button("Clear All History for This User", use_container_width=True):
        st.session_state[chats_key] = {}
        save_all_chats(user_id, {}, auto_save=True)
        st.session_state[active_key] = create_new_chat(user_id, st.session_state[chats_key], auto_save=user_settings["auto_save_history"])
        st.session_state["active_page"] = "chat"
        st.rerun()

    st.divider()
    st.markdown("**Saved Chat History**")
    for cid in reversed(list(cur_chats.keys())):
        item = cur_chats[cid]
        label = f"{item.get('title', 'Chat')} ({item.get('updated_at', '')})"
        is_current = cid == cur_active
        if st.button(
            f"{'• ' if is_current else ''}{label}",
            key=f"dialog_chat_{user_id}_{cid}",
            use_container_width=True,
        ):
            st.session_state[active_key] = cid
            st.session_state["active_page"] = "chat"
            st.rerun()


@st.dialog("Send Image or Document")
def open_attach_dialog():
    file = st.file_uploader(
        "Choose an image or document",
        type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "csv", "docx"],
    )
    caption = st.text_input("Write a message / edit instruction (optional)", placeholder="")
    if file is not None:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Send Now", type="primary", use_container_width=True):
                if enqueue_user_turn(
                    user_id,
                    user_plan,
                    media_dir,
                    st.session_state[chats_key],
                    active_chat,
                    caption,
                    user_settings,
                    attachment={
                        "name": file.name,
                        "mime": file.type or "application/octet-stream",
                        "bytes": file.getvalue(),
                    },
                ):
                    st.rerun()
        with c2:
            if st.button("Attach Only", use_container_width=True):
                st.session_state["pending_attachment"] = {
                    "name": file.name,
                    "mime": file.type or "application/octet-stream",
                    "bytes": file.getvalue(),
                }
                st.rerun()


@st.dialog("Record & Send Voice")
def open_voice_dialog():
    audio = st.audio_input("Tap to record")
    note = st.text_input("Add text note (optional)", placeholder="")
    if audio is not None:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Send Voice", type="primary", use_container_width=True):
                if enqueue_user_turn(
                    user_id,
                    user_plan,
                    media_dir,
                    st.session_state[chats_key],
                    active_chat,
                    note,
                    user_settings,
                    voice={
                        "mime": audio.type or "audio/wav",
                        "bytes": audio.getvalue(),
                    },
                ):
                    st.rerun()
        with c2:
            if st.button("Attach Only", use_container_width=True):
                st.session_state["pending_voice"] = {
                    "mime": audio.type or "audio/wav",
                    "bytes": audio.getvalue(),
                }
                st.rerun()


# Fixed top-left three-dot menu button
if st.button("⋮", key="open_menu_btn", help="Menu & History"):
    open_menu_dialog()

active_page = st.session_state.setdefault("active_page", "chat")

status_toast = st.session_state.pop("status_toast", None)
if status_toast:
    kind, msg = status_toast
    st.toast(msg, icon="✅" if kind == "success" else "ℹ️")

if active_page == "premium":
    st.markdown('<div class="hide-pill page-mode"></div>', unsafe_allow_html=True)
    render_premium_page()
    st.stop()

if active_page == "settings":
    st.markdown('<div class="hide-pill page-mode"></div>', unsafe_allow_html=True)
    render_settings_page()
    st.stop()

# Top header
_, top_header = st.columns([0.14, 0.86], vertical_alignment="center")
with top_header:
    render_logo(AI_NAME)

st.caption(f"An AI that helps your daily occurrences. Developed by {CREATOR_FULL_NAME}")

messages = active_chat["messages"]

for msg in messages:
    with st.chat_message(msg["role"]):
        if msg.get("content"):
            st.markdown(msg["content"])
        if msg.get("audio_path") and os.path.exists(msg["audio_path"]):
            st.audio(msg["audio_path"])
        if msg.get("image_path") and os.path.exists(msg["image_path"]):
            st.image(msg["image_path"], use_container_width=True)

# Stream pending AI reply right after user's message is already visible
pending_turn = st.session_state.get("pending_turn")
if pending_turn and pending_turn.get("chat_id") == st.session_state[active_key]:
    clean_text = pending_turn.get("clean_text", "")
    image_path = pending_turn.get("image_path")
    gemini_parts = pending_turn.get("gemini_parts", [])
    auto_save = bool(user_settings.get("auto_save_history", True))

    image_mode = user_settings.get("image_mode", "Auto")
    prev_messages = messages[:-1]
    want_edit = (image_mode == "Pro Edit") or (
        image_mode == "Auto"
        and (image_path is not None or (is_image_edit_request(clean_text) and find_latest_image_path(prev_messages) is not None))
    )
    want_create = (image_mode == "Create") or (
        image_mode == "Auto" and not want_edit and is_image_create_request(clean_text)
    )

    with st.chat_message("assistant"):
        if want_edit or want_create:
            src_img = image_path or find_latest_image_path(prev_messages)
            with st.spinner("Generating / editing image..."):
                out_img, note = generate_or_edit_image(
                    client,
                    media_dir,
                    clean_text or "Enhance this image professionally",
                    source_image_path=src_img,
                    is_edit=want_edit and src_img is not None,
                )
            st.markdown(note)
            if out_img:
                st.image(out_img, use_container_width=True)
            assistant_msg = {"role": "assistant", "content": note}
            if out_img:
                assistant_msg["image_path"] = out_img
            messages.append(assistant_msg)
        else:
            recent_messages = messages[-12:] if user_plan == "pro" else messages[-6:]
            history_lines = [
                f"{'User' if m['role'] == 'user' else 'Assistant'}: {m.get('content', '')}"
                for m in recent_messages[:-1]
            ]
            contents_payload = []
            if history_lines:
                contents_payload.append("Recent chat context:\n" + "\n".join(history_lines))
            contents_payload.append(f"Current user message: {clean_text}")
            contents_payload.extend(gemini_parts)

            if user_plan == "pro":
                max_tokens = PRO_MAX_OUTPUT_TOKENS
            else:
                max_tokens = FREE_CODE_MAX_OUTPUT_TOKENS if is_long_code_request(clean_text) else FREE_MAX_OUTPUT_TOKENS

            final_text = st.write_stream(
                stream_gemini_reply(
                    client=client,
                    system_instruction=system_instruction,
                    contents_payload=contents_payload,
                    max_tokens=max_tokens,
                    temperature=float(user_settings.get("temperature", 0.8)),
                    allow_continuation=(user_plan == "pro" and is_long_code_request(clean_text)),
                )
            )
            reply_text = (final_text or "").strip() if isinstance(final_text, str) else ""
            messages.append({"role": "assistant", "content": reply_text or "No response received."})

    if user_plan != "pro":
        increment_daily_usage(user_id)
    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(user_id, st.session_state[chats_key], auto_save=auto_save)
    st.session_state.pop("pending_turn", None)
    st.rerun()

pending_att = st.session_state.get("pending_attachment")
pending_voice = st.session_state.get("pending_voice")
if pending_att or pending_voice:
    chip_cols = st.columns([0.82, 0.18])
    with chip_cols[0]:
        parts_lbl = []
        if pending_att:
            parts_lbl.append(f"Attachment: {pending_att['name']}")
        if pending_voice:
            parts_lbl.append("Voice ready")
        st.caption(" | ".join(parts_lbl))
    with chip_cols[1]:
        if st.button("✕", key="clear_pending_btn", help="Remove attachment"):
            st.session_state.pop("pending_attachment", None)
            st.session_state.pop("pending_voice", None)
            st.rerun()

# Gemini-style pill composer: [+] [Ask Thara AI...] [➤] [🎤]
msg_counter = st.session_state.setdefault(f"msg_counter_{active_key}", 0)
submitted = False
typed_text = ""

with st.container(key="pill_wrap"):
    c_plus, c_form, c_mic = st.columns([0.11, 0.78, 0.11], vertical_alignment="center")
    with c_plus:
        if st.button("＋", key="composer_plus_btn", help="Send image or document"):
            open_attach_dialog()
    with c_form:
        with st.form(key=f"pill_form_{active_key}_{msg_counter}", clear_on_submit=True):
            fc_input, fc_send = st.columns([0.84, 0.16], vertical_alignment="center")
            with fc_input:
                typed_text = st.text_input(
                    "Message",
                    placeholder="Ask Thara AI...",
                    label_visibility="collapsed",
                )
            with fc_send:
                submitted = st.form_submit_button("➤", type="primary", help="Send message")
    with c_mic:
        if st.button("🎤", key="composer_mic_btn", help="Record & send voice"):
            open_voice_dialog()

if submitted and (typed_text.strip() or pending_att or pending_voice):
    if enqueue_user_turn(
        user_id,
        user_plan,
        media_dir,
        st.session_state[chats_key],
        active_chat,
        typed_text,
        user_settings,
        attachment=pending_att,
        voice=pending_voice,
    ):
        st.session_state.pop("pending_attachment", None)
        st.session_state.pop("pending_voice", None)
        st.session_state[f"msg_counter_{active_key}"] = msg_counter + 1
        st.rerun()
