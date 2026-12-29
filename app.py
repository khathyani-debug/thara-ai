import hashlib
import json
import os
import re
import secrets
import time
import uuid
from datetime import datetime, timedelta
from urllib.parse import urlencode

import requests
import streamlit as st
from google import genai
from google.genai import types
from header import render_logo

AI_NAME = "Thara AI"
CREATOR_NAME = "MASUM (NTX)"
CREATOR_FULL_NAME = "MASUM (NTX)"

ADMIN_SUPPORT_EMAIL = "khathyani@gmail.com"
DEFAULT_ADMIN_EMAILS = {ADMIN_SUPPORT_EMAIL}

PERSIST_ROOT = (
    os.getenv("THARA_DATA_DIR", "").strip()
    or ("/mount/data/thara_ai" if os.path.isdir("/mount/data") else ".")
)

HISTORY_DIR = os.path.join(PERSIST_ROOT, "chat_histories")
MEDIA_DIR = os.path.join(PERSIST_ROOT, "chat_media")
USAGE_DIR = os.path.join(PERSIST_ROOT, "user_usage")
EMAIL_USERS_FILE = os.path.join(USAGE_DIR, "email_users.json")
USER_SETTINGS_FILE = os.path.join(USAGE_DIR, "user_settings.json")

PROMO_CODE_BLACK = "NTX-khathyani"
PROMO_CODE_BLUE = "MAHAMAYA"

PROMO_BLACK_DAYS = 15
PROMO_BLUE_DAYS = 30

CARD_PLAN_DURATIONS = {
    "7 Days": 7,
    "15 Days": 15,
    "1 Month": 30,
    "1 Year": 365,
}

CARD_OPTIONS = ["Visa", "Mastercard", "Credit Card", "Debit Card"]
BADGE_OPTIONS = ["Gold", "Blue", "Black"]

FREE_DAILY_MSG_LIMIT = 70
FREE_MAX_OUTPUT_TOKENS = 1600
FREE_CODE_MAX_OUTPUT_TOKENS = 1200
PRO_MAX_OUTPUT_TOKENS = 65536
PRO_MAX_CONTINUATIONS = 25

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

TEXT_MODELS = [
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
]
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
        padding-top: 3.3rem !important;
        padding-bottom: 9.8rem !important;
        max-width: 980px !important;
    }

    .page-mode .block-container {
        padding-top: 2.6rem !important;
        padding-bottom: 2.2rem !important;
    }

    .auth-wrap { max-width: 480px; margin: 0.4rem auto 0 auto; }
    .auth-tagline { font-size: 0.96rem; opacity: 0.85; margin: 0.2rem 0 0.8rem 0; }
    .auth-heading { font-size: 1.75rem; font-weight: 800; margin: 0.5rem 0 0.2rem 0; line-height: 1.25; }
    .auth-sub { font-size: 0.98rem; font-weight: 600; opacity: 0.85; margin: 0 0 1.05rem 0; }
    .auth-stepper { display: flex; gap: 6px; margin: 0.35rem 0 0.95rem 0; }
    .auth-dot { height: 4px; flex: 1; border-radius: 999px; background: rgba(148, 163, 184, 0.28); }
    .auth-dot.active { background: #2563eb; }

    .st-key-google_login_btn a,
    .st-key-google_login_btn button,
    .st-key-auth_primary_btn button {
        background: linear-gradient(135deg, #2563eb, #1d4ed8) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 14px !important;
        padding: 0.72rem 1.2rem !important;
        font-size: 1.02rem !important;
        font-weight: 700 !important;
    }
    .st-key-auth_secondary_btn button {
        background: #334155 !important;
        color: #f8fafc !important;
        border: none !important;
        border-radius: 14px !important;
    }

    .hide-pill .st-key-pill_wrap { display: none !important; }

    .st-key-open_menu_btn {
        position: fixed !important;
        top: 0.65rem !important;
        left: 0.8rem !important;
        z-index: 999990 !important;
        width: auto !important;
    }
    .st-key-open_menu_btn button {
        border-radius: 15px !important;
        min-width: 2.85rem !important;
        height: 2.75rem !important;
        font-size: 1.38rem !important;
        font-weight: 800 !important;
        background: linear-gradient(145deg, #ffffff, #eef4ff) !important;
        color: #0f172a !important;
        border: 1.5px solid rgba(59, 130, 246, 0.35) !important;
        box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.65), 0 8px 22px rgba(37, 99, 235, 0.25) !important;
    }

    [data-testid="stDialog"] > div > div { border-radius: 26px !important; }
    .st-key-menu_premium_btn button { background: linear-gradient(135deg, #dc2626, #b91c1c) !important; color: #fff !important; border: none !important; font-weight: 700 !important; }
    .st-key-back_to_chat_btn button { border-radius: 12px !important; font-weight: 800 !important; background: #0f172a !important; color: #fff !important; }
    .st-key-apply_promo_btn button:not(:disabled) { background: linear-gradient(135deg, #dc2626, #b91c1c) !important; color: #fff !important; border: none !important; }

    [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessageAvatarAssistant"] { display: none !important; }

    [data-testid="stChatMessage"] {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 0.35rem 0 !important;
        width: 100% !important;
        display: flex !important;
    }

    /* Dynamic cloud user bubble: shrinks on short text, grows on long text */
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
        justify-content: flex-end !important;
        padding: 0.75rem 0.35rem !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
        position: relative !important;
        display: inline-block !important;
        width: fit-content !important;
        min-width: 0 !important;
        max-width: min(72%, 440px) !important;
        margin-left: auto !important;
        padding: 0.95rem 1.45rem !important;
        color: #0f172a !important;
        font-size: 0.98rem !important;
        font-weight: 700 !important;
        line-height: 1.4 !important;
        overflow: visible !important;
        overflow-wrap: anywhere !important;
        word-break: break-word !important;
        background:
            radial-gradient(circle at 18% 15%, #ffffff 0 18px, transparent 19px),
            radial-gradient(circle at 52% 8%,  #ffffff 0 22px, transparent 23px),
            radial-gradient(circle at 82% 18%, #ffffff 0 18px, transparent 19px),
            radial-gradient(circle at 92% 55%, #f1f6ff 0 16px, transparent 17px),
            radial-gradient(circle at 75% 90%, #e8f1ff 0 18px, transparent 19px),
            radial-gradient(circle at 45% 94%, #e8f1ff 0 20px, transparent 21px),
            radial-gradient(circle at 18% 88%, #eef5ff 0 17px, transparent 18px),
            linear-gradient(180deg, #ffffff 0%, #eaf2ff 100%) !important;
        border-radius: 34px !important;
        box-shadow: 0 10px 24px rgba(15, 23, 42, 0.12) !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"]::before,
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"]::after {
        display: none !important;
        content: none !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p {
        margin: 0 !important;
        color: inherit !important;
    }

    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) { justify-content: flex-start !important; }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] {
        display: block !important;
        background: transparent !important;
        padding: 0 !important;
        max-width: 94% !important;
    }

    .ai-disclaimer { font-size: 0.78rem; color: #6b7280; margin-top: 0.25rem; }
    .pro-name-row { display: inline-flex; align-items: center; gap: 6px; font-size: 1.08rem; font-weight: 800; }
    .fb-verified-badge { display: inline-flex; width: 20px; height: 20px; }
    .fb-verified-badge svg { width: 20px; height: 20px; }

    /* Wide full-width typing box inside composer pill */
    .st-key-pill_wrap {
        position: fixed !important;
        bottom: 1.5rem !important;
        left: 50% !important;
        transform: translateX(-50%) !important;
        width: min(820px, calc(100vw - 0.9rem)) !important;
        z-index: 999980 !important;
        background: #ffffff !important;
        border-radius: 26px !important;
        padding: 0.55rem 0.65rem !important;
        box-shadow: 0 10px 30px rgba(15, 23, 42, 0.16) !important;
        border: 1px solid rgba(15, 23, 42, 0.1) !important;
    }
    .st-key-pill_wrap [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 0.35rem !important;
    }
    .st-key-pill_wrap [data-testid="stColumn"]:nth-child(1) { flex: 0 0 46px !important; width: 46px !important; }
    .st-key-pill_wrap [data-testid="stColumn"]:nth-child(2) { flex: 1 1 auto !important; width: 100% !important; }
    .st-key-pill_wrap [data-testid="stColumn"]:nth-child(3) { flex: 0 0 44px !important; width: 44px !important; }

    .st-key-pill_wrap [data-testid="stForm"] { border: none !important; padding: 0 !important; margin: 0 !important; }
    .st-key-pill_wrap [data-testid="stForm"] [data-testid="stColumn"]:nth-child(1) {
        flex: 1 1 auto !important;
        width: 100% !important;
    }
    .st-key-pill_wrap [data-testid="stForm"] [data-testid="stColumn"]:nth-child(2) {
        flex: 0 0 48px !important;
        width: 48px !important;
    }
    .st-key-pill_wrap .stTextInput,
    .st-key-pill_wrap .stTextInput > div,
    .st-key-pill_wrap .stTextInput input {
        width: 100% !important;
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        font-size: 1.02rem !important;
        height: 2.75rem !important;
    }

    .st-key-composer_plus_btn,
    .st-key-composer_plus_btn button {
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        width: 44px !important;
        height: 44px !important;
        border-radius: 50% !important;
        background: #eef4ff !important;
        border: 1.5px solid rgba(15, 23, 42, 0.18) !important;
        color: #0f172a !important;
        font-size: 2rem !important;
        font-weight: 900 !important;
        opacity: 1 !important;
        visibility: visible !important;
        padding: 0 !important;
    }
    .st-key-composer_mic_btn button {
        border: none !important;
        background: transparent !important;
        width: 42px !important;
        height: 42px !important;
        padding: 0 !important;
        border-radius: 999px !important;
        color: #111827 !important;
    }
    .st-key-pill_wrap button[kind="primaryFormSubmit"],
    .st-key-pill_wrap button[data-testid="stBaseButton-primaryFormSubmit"] {
        background: #a8d1ff !important;
        color: #0f172a !important;
        border: none !important;
        width: 46px !important;
        height: 46px !important;
        min-width: 46px !important;
        border-radius: 999px !important;
        padding: 0 !important;
        font-size: 1.4rem !important;
        font-weight: 700 !important;
    }

    .plus-handle { width: 44px; height: 5px; border-radius: 999px; background: rgba(148, 163, 184, 0.55); margin: 0 auto 0.85rem auto; }
    .plus-row-title { font-size: 1.04rem; font-weight: 700; margin: 0; }
    .plus-row-sub { font-size: 0.88rem; opacity: 0.72; margin: 0.1rem 0 0 0; }
    .plus-pill-badge { display: inline-block; padding: 0.25rem 0.75rem; border-radius: 999px; background: rgba(148, 163, 184, 0.18); font-size: 0.85rem; font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)


def apply_theme_css(theme_mode: str) -> None:
    if theme_mode == "Dark":
        st.markdown(
            """
            <style>
            .stApp { background-color: #0e1117 !important; color: #f3f4f6 !important; }
            .st-key-pill_wrap { background: #1e1f22 !important; border-color: rgba(255,255,255,0.14) !important; }
            .st-key-pill_wrap input { color: #f9fafb !important; }
            .st-key-composer_plus_btn button { background: #273244 !important; color: #fff !important; }
            .st-key-composer_mic_btn button { color: #f8fafc !important; }
            [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
                color: #f8fafc !important;
                background:
                    radial-gradient(circle at 18% 15%, #2c3a4f 0 18px, transparent 19px),
                    radial-gradient(circle at 52% 8%,  #2c3a4f 0 22px, transparent 23px),
                    radial-gradient(circle at 82% 18%, #2c3a4f 0 18px, transparent 19px),
                    radial-gradient(circle at 92% 55%, #232f42 0 16px, transparent 17px),
                    radial-gradient(circle at 75% 90%, #1d2738 0 18px, transparent 19px),
                    radial-gradient(circle at 45% 94%, #1d2738 0 20px, transparent 21px),
                    linear-gradient(180deg, #2c3a4f 0%, #1b2432 100%) !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <style>
            .stApp { background-color: #ffffff !important; color: #111827 !important; }
            .st-key-pill_wrap { background: #ffffff !important; border-color: rgba(15,23,42,0.1) !important; }
            .st-key-pill_wrap input { color: #111827 !important; }
            .st-key-composer_plus_btn button { background: #eef4ff !important; color: #0f172a !important; }
            .st-key-composer_mic_btn button { color: #111827 !important; }
            </style>
            """,
            unsafe_allow_html=True,
        )


def normalize_badge_color(badge: str) -> str:
    val = (badge or "blue").strip().lower()
    if val in ("gold", "golden"): return "gold"
    if val in ("black", "dark"): return "black"
    return "blue"


def get_fb_badge_svg(badge_color: str) -> str:
    norm = normalize_badge_color(badge_color)
    palette = {
        "blue": ("#0866FF", "#0052CC", "Meta Verified Blue"),
        "gold": ("#F5B800", "#C98A00", "Meta Verified Gold"),
        "black": ("#18191A", "#050505", "Meta Verified Black"),
    }
    fill_main, fill_shadow, title_text = palette[norm]
    rosette = "M12 1.6l2.35 1.85 2.95-.42 1.25 2.72 2.72 1.25-.42 2.95L22.4 12l-1.85 2.35.42 2.95-2.72 1.25-1.25 2.72-2.95-.42L12 22.4l-2.35-1.85-2.95.42-1.25-2.72-2.72-1.25.42-2.95L1.6 12l1.85-2.35-.42-2.95 2.72-1.25 1.25-2.72 2.95.42L12 1.6z"
    return (
        f'<span class="fb-verified-badge" title="{title_text}">'
        '<svg viewBox="0 0 24 24">'
        f'<path d="{rosette}" fill="{fill_main}" stroke="{fill_shadow}" stroke-width="0.45"/>'
        '<path d="M10.45 15.65l-3.1-3.1 1.4-1.4 1.7 1.7 4.95-4.95 1.4 1.4-6.35 6.35z" fill="#FFFFFF"/>'
        "</svg></span>"
    )


def render_name_with_badge(full_name: str, is_pro: bool, badge_color: str = "blue") -> str:
    safe_name = (full_name or "User").strip()
    if is_pro:
        return f'<div class="pro-name-row"><span>{safe_name}</span>{get_fb_badge_svg(badge_color)}</div>'
    return f'<div class="pro-name-row"><span>{safe_name}</span></div>'


def render_mic_icon_html() -> None:
    st.markdown(
        """
        <div style="display:flex;align-items:center;justify-content:center;height:2.6rem;pointer-events:none;margin-bottom:-2.95rem;position:relative;z-index:2;">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1">
                <rect x="9" y="2" width="6" height="12" rx="3"></rect>
                <path d="M5 10v1a7 7 0 0 0 14 0v-1"></path>
                <line x1="12" y1="18" x2="12" y2="22"></line>
            </svg>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_message_content(text: str, msg_idx: int = 0) -> None:
    if not text:
        return
    st.markdown(text)
    code_blocks = re.findall(r"```(?:[a-zA-Z0-9_-]+)?\n(.*?)```", text, flags=re.DOTALL)
    if code_blocks:
        joined_code = "\n\n".join(b.strip() for b in code_blocks)
        with st.expander("📋 Copy Code", expanded=False):
            st.code(joined_code)


def _read_json(path: str, default):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _write_json(path: str, data) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def get_default_settings() -> dict:
    return {"theme": "Light", "temperature": 0.9, "personal_intel": True}


def save_user_settings_to_disk(user_email: str, settings: dict) -> None:
    norm = (user_email or "").strip().lower()
    if not norm:
        return
    data = _read_json(USER_SETTINGS_FILE, {})
    if not isinstance(data, dict):
        data = {}
    data[norm] = {
        "theme": settings.get("theme", "Light"),
        "temperature": float(settings.get("temperature", 0.9)),
        "personal_intel": bool(settings.get("personal_intel", True)),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    _write_json(USER_SETTINGS_FILE, data)


def get_user_settings(user_id: str, user_email: str = "") -> dict:
    key = f"settings_{user_id}"
    defaults = get_default_settings()
    if key not in st.session_state:
        disk_map = _read_json(USER_SETTINGS_FILE, {})
        saved = disk_map.get((user_email or "").strip().lower(), {}) if isinstance(disk_map, dict) else {}
        merged = defaults.copy()
        if isinstance(saved, dict):
            if saved.get("theme") in ("Light", "Dark"):
                merged["theme"] = saved["theme"]
            if isinstance(saved.get("temperature"), (int, float)):
                merged["temperature"] = float(saved["temperature"])
            if "personal_intel" in saved:
                merged["personal_intel"] = bool(saved["personal_intel"])
        st.session_state[key] = merged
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


def load_email_users() -> dict:
    data = _read_json(EMAIL_USERS_FILE, {})
    return data if isinstance(data, dict) else {}


def save_email_users(users: dict) -> None:
    _write_json(EMAIL_USERS_FILE, users)


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    if "$" not in (stored or ""):
        return False
    salt, expected = stored.split("$", 1)
    return secrets.compare_digest(hash_password(password, salt).split("$", 1)[1], expected)


def get_resend_api_key() -> str:
    resend_section = st.secrets.get("resend", {}) if hasattr(st.secrets, "get") else {}
    return (
        str(st.secrets.get("RESEND_API_KEY", "") or "")
        or str(resend_section.get("api_key", "") if hasattr(resend_section, "get") else "")
        or os.getenv("RESEND_API_KEY", "")
    ).strip()


def send_otp_email(to_email: str, code: str) -> tuple[bool, str]:
    api_key = get_resend_api_key()
    if not api_key:
        return False, "RESEND_API_KEY is not configured."
    try:
        resp = requests.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "from": f"{AI_NAME} <onboarding@resend.dev>",
                "to": [to_email],
                "subject": f"{code} is your {AI_NAME} verification code",
                "html": f"<h3>{AI_NAME}</h3><p>Code: <b>{code}</b> (expires in 5 minutes)</p>",
            },
            timeout=20,
        )
        return (resp.status_code in (200, 201)), "" if resp.status_code in (200, 201) else resp.text
    except Exception as e:
        return False, str(e)


def get_admin_emails() -> set[str]:
    emails = set(DEFAULT_ADMIN_EMAILS)
    try:
        for key in ("admin_emails", "ADMIN_EMAILS"):
            raw = st.secrets.get(key)
            if isinstance(raw, str):
                emails.update(e.strip().lower() for e in raw.split(",") if e.strip())
            elif isinstance(raw, (list, tuple, set)):
                emails.update(str(e).strip().lower() for e in raw if str(e).strip())
    except Exception:
        pass
    return emails


def is_admin_user(email: str) -> bool:
    return bool((email or "").strip().lower()) and (email or "").strip().lower() in get_admin_emails()


def load_blocked_users() -> dict:
    data = _read_json(os.path.join(USAGE_DIR, "blocked_users.json"), {})
    return data if isinstance(data, dict) else {}


def set_user_blocked(email: str, blocked: bool, reason: str = "") -> None:
    norm = (email or "").strip().lower()
    if not norm:
        return
    data = load_blocked_users()
    data[norm] = {"blocked": bool(blocked), "reason": reason.strip(), "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    _write_json(os.path.join(USAGE_DIR, "blocked_users.json"), data)


def is_user_blocked(email: str) -> bool:
    entry = load_blocked_users().get((email or "").strip().lower())
    return isinstance(entry, dict) and bool(entry.get("blocked", False))


def load_login_logs() -> list:
    data = _read_json(os.path.join(USAGE_DIR, "login_logs.json"), [])
    return data if isinstance(data, list) else []


def save_bug_report(reporter_email: str, reporter_name: str, area: str, details: str) -> dict:
    path = os.path.join(USAGE_DIR, "bug_reports.json")
    reports = _read_json(path, [])
    if not isinstance(reports, list):
        reports = []
    entry = {
        "id": str(uuid.uuid4())[:8],
        "email": (reporter_email or "").strip().lower(),
        "full_name": (reporter_name or "").strip(),
        "area": area,
        "details": details.strip(),
        "status": "Open",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    reports.append(entry)
    _write_json(path, reports)
    return entry


def build_mailto_link(subject: str, body: str) -> str:
    return f"mailto:{ADMIN_SUPPORT_EMAIL}?{urlencode({'subject': subject, 'body': body})}"


def load_subscriptions() -> dict:
    data = _read_json(os.path.join(USAGE_DIR, "subscriptions.json"), {})
    return data if isinstance(data, dict) else {}


def get_user_subscription(email: str) -> dict:
    norm = (email or "").strip().lower()
    if not norm:
        return {"plan": "free", "badge": "blue", "expired": False}
    entry = load_subscriptions().get(norm)
    if isinstance(entry, dict) and entry.get("plan") == "pro":
        exp = entry.get("expires_at")
        if exp:
            try:
                if datetime.now() >= datetime.fromisoformat(exp):
                    return {"plan": "free", "badge": "blue", "expired": True}
            except Exception:
                pass
        return {"plan": "pro", "badge": normalize_badge_color(entry.get("badge") or "blue"), "expired": False}
    return {"plan": "free", "badge": "blue", "expired": False}


def count_active_pro_users(subs_map: dict) -> int:
    return sum(1 for em, entry in subs_map.items() if isinstance(entry, dict) and entry.get("plan") == "pro" and get_user_subscription(em).get("plan") == "pro")


def activate_pro_subscription(email: str, source: str, badge_color: str, duration_days: int, duration_label: str) -> None:
    norm = (email or "").strip().lower()
    subs = load_subscriptions()
    now = datetime.now()
    subs[norm] = {
        "plan": "pro",
        "badge": normalize_badge_color(badge_color),
        "source": source,
        "duration_days": duration_days,
        "duration_label": duration_label,
        "activated_at": now.isoformat(),
        "expires_at": (now + timedelta(days=duration_days)).isoformat(),
    }
    _write_json(os.path.join(USAGE_DIR, "subscriptions.json"), subs)


def cancel_pro_subscription(email: str) -> None:
    norm = (email or "").strip().lower()
    subs = load_subscriptions()
    subs[norm] = {"plan": "free", "cancelled_at": datetime.now().isoformat()}
    _write_json(os.path.join(USAGE_DIR, "subscriptions.json"), subs)


def is_valid_card_number(card_num: str) -> bool:
    return 13 <= len(re.sub(r"\D", "", card_num or "")) <= 19


def is_valid_expiry(expiry: str) -> bool:
    m = re.match(r"^(0[1-9]|1[0-2])/(\d{2})$", (expiry or "").strip())
    if not m:
        return False
    month, year = int(m.group(1)), 2000 + int(m.group(2))
    now = datetime.now()
    return (year > now.year) or (year == now.year and month >= now.month)


def sanitize_user_id(raw_uid: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "", (raw_uid or "").strip())[:32] or "guest"


def email_to_google_key(email: str) -> str:
    return f"g_{hashlib.sha256((email or '').strip().lower().encode('utf-8')).hexdigest()[:16]}"


def get_daily_usage(user_id: str) -> int:
    today = datetime.now().strftime("%Y-%m-%d")
    data = _read_json(os.path.join(USAGE_DIR, f"usage_{sanitize_user_id(user_id)}.json"), {})
    return int(data.get("count", 0)) if isinstance(data, dict) and data.get("date") == today else 0


def increment_daily_usage(user_id: str) -> int:
    today = datetime.now().strftime("%Y-%m-%d")
    current = get_daily_usage(user_id) + 1
    _write_json(os.path.join(USAGE_DIR, f"usage_{sanitize_user_id(user_id)}.json"), {"date": today, "count": current})
    return current


def get_history_file(user_key: str) -> str:
    safe = sanitize_user_id(user_key)
    return os.path.join(HISTORY_DIR, f"{safe}.json") if user_key.startswith("g_") else os.path.join(HISTORY_DIR, f"user_{safe}.json")


def get_user_media_dir(user_key: str) -> str:
    path = os.path.join(MEDIA_DIR, sanitize_user_id(user_key))
    os.makedirs(path, exist_ok=True)
    return path


def load_all_chats(user_key: str) -> dict:
    data = _read_json(get_history_file(user_key), {})
    return data if isinstance(data, dict) else {}


def save_all_chats(user_key: str, chats: dict) -> None:
    _write_json(get_history_file(user_key), chats)


def create_new_chat(user_key: str, chats: dict) -> str:
    cid = str(uuid.uuid4())[:8]
    chats[cid] = {"title": "New Chat", "updated_at": datetime.now().strftime("%d %b %H:%M"), "messages": []}
    save_all_chats(user_key, chats)
    return cid


def clear_current_chat(user_id: str, chats: dict, active_id: str) -> None:
    if active_id in chats:
        chats[active_id]["messages"] = []
        chats[active_id]["title"] = "New Chat"
        chats[active_id]["updated_at"] = datetime.now().strftime("%d %b %H:%M")
        save_all_chats(user_id, chats)


def clear_all_chat_history(user_id: str) -> str:
    fresh = {}
    new_id = create_new_chat(user_id, fresh)
    st.session_state[f"chats_{user_id}"] = fresh
    st.session_state[f"active_chat_{user_id}"] = new_id
    return new_id


def build_google_auth_url(oauth_cfg: dict, state: str) -> str:
    return f"{GOOGLE_AUTH_URL}?{urlencode({'client_id': oauth_cfg['client_id'], 'redirect_uri': oauth_cfg['redirect_uri'], 'response_type': 'code', 'scope': 'openid email profile', 'state': state, 'prompt': 'select_account'})}"


def exchange_code_for_user(oauth_cfg: dict, code: str) -> dict:
    token_resp = requests.post(
        GOOGLE_TOKEN_URL,
        data={"code": code, "client_id": oauth_cfg["client_id"], "client_secret": oauth_cfg["client_secret"], "redirect_uri": oauth_cfg["redirect_uri"], "grant_type": "authorization_code"},
        timeout=20,
    )
    token_resp.raise_for_status()
    access_token = token_resp.json().get("access_token")
    info_resp = requests.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}, timeout=20)
    info_resp.raise_for_status()
    info = info_resp.json()
    email = str(info.get("email") or "").strip().lower()
    first_name = str(info.get("given_name") or "").strip()
    last_name = str(info.get("family_name") or "").strip()
    full_name = str(info.get("name") or "").strip() or f"{first_name} {last_name}".strip() or email.split("@")[0]
    return {"email": email, "first_name": first_name, "last_name": last_name, "full_name": full_name, "picture": str(info.get("picture") or "").strip()}


def record_login_event(user_info: dict) -> None:
    path = os.path.join(USAGE_DIR, "login_logs.json")
    logs = load_login_logs()
    email = (user_info.get("email") or "").strip().lower()
    logs.append({"user_key": email_to_google_key(email), "email": email, "full_name": user_info.get("full_name", ""), "logged_in_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    _write_json(path, logs)


def logout_user() -> None:
    for k in [k for k in st.session_state.keys() if k.startswith(("chats_", "active_chat_", "settings_", "fresh_session_"))]:
        del st.session_state[k]
    for k in ["google_user", "login_logged", "oauth_state", "pending_attachment", "pending_voice", "pending_turn", "confirm_clear_all_history", "confirm_cancel_premium", "active_page", "status_toast", "open_bug_dialog", "auth_step", "auth_email", "auth_pwd_hash", "auth_otp", "auth_otp_exp", "composer_mode_prefix"]:
        st.session_state.pop(k, None)
    st.query_params.clear()
    st.rerun()


def is_long_code_request(text: str) -> bool:
    lowered = (text or "").lower()
    return any(k in lowered for k in ("code", "python", "javascript", "html", "css", "react", "script", "lines", "project", "app", "কোড", "পাইথন", "প্রজেক্ট", "লাইন"))


def is_insult_or_creator_attack(text: str) -> bool:
    lowered = (text or "").lower()
    patterns = [
        r"\b(stupid|idiot|dumb|trash|garbage|useless|moron|loser|scam|fake|suck|sucks|f\*ck|fuck|bitch|shit|mad)\b",
        r"(বাজে|ফালতু|চোর|গাধা|বলদ|হারামি|শুয়োর|নর্দমা|কুকুর|অপদার্থ|ভুয়া|উল্টাপাল্টা|খচ্চর|পাগল|ছাগল|গোবর|মাথা)",
        r"(faltu|baje|bolod|gadha|chora|harami|bokachoda|pagol|chagol|bakwas)",
    ]
    return any(re.search(p, lowered) for p in patterns)


def is_image_create_request(text: str) -> bool:
    lowered = (text or "").lower()
    return bool(re.search(r"\b(create|generate|draw|make|design|render)\b.*\b(image|picture|photo|logo|wallpaper|art)\b|(ইমেজ|ছবি|লোগো|ওয়ালপেপার|আর্ট).*(বানা|তৈরি|আঁক|ডিজাইন)", lowered))


def is_image_edit_request(text: str) -> bool:
    lowered = (text or "").lower()
    if any(k in lowered for k in ("solve", "homework", "chemistry", "physics", "math", "রসায়ন", "বাড়ির কাজ", "সমাধান")):
        return False
    return bool(re.search(r"\b(retouch|upscale|colorize|remove background|change background)\b|\b(edit|enhance|fix)\b.*\b(image|photo|picture)\b", lowered))


def find_latest_image_path(messages: list) -> str | None:
    for msg in reversed(messages):
        p = msg.get("image_path")
        if p and os.path.exists(p):
            return p
    return None


def detect_user_style(text: str) -> str:
    raw = (text or "").strip()
    if not raw: return "english"
    if re.search(r"[\u0980-\u09FF]", raw): return "bangla"
    if re.search(r"[^\x00-\x7F]", raw): return "other"
    tokens = set(re.findall(r"[a-zA-Z']+", raw.lower()))
    banglish = {"ami", "tumi", "tui", "tor", "tomar", "toke", "amar", "ki", "kemon", "koris", "korcho", "na", "nah", "bhalo", "valo"}
    return "banglish" if tokens & banglish else "english"


def normalize_first_person_echo(text: str, user_text: str) -> str:
    if not text: return text
    u = (user_text or "").lower()
    if not any(k in u for k in ("tor ", "tomar ", "tumi ", "tui ", "তোর ", "তোমার ", "তুমি ", "তুই ")):
        return text
    out = re.sub(r"(?im)^(tor|tomar)\b", "Amar", text)
    return re.sub(r"(?m)^(তোর|তোমার)\b", "আমার", out)


def generate_or_edit_image(client: genai.Client, media_dir: str, prompt: str, source_image_path: str | None = None, is_edit: bool = False) -> tuple[str | None, str]:
    parts = []
    if is_edit and source_image_path and os.path.exists(source_image_path):
        with open(source_image_path, "rb") as f:
            src_bytes = f.read()
        mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(os.path.splitext(source_image_path)[1].lower(), "image/png")
        parts.append(types.Part.from_bytes(data=src_bytes, mime_type=mime))
        parts.append(f"Professionally edit this image according to: {prompt}.")
    else:
        parts.append(f"Generate a high-resolution, professional image for: {prompt}.")

    for model_name in IMAGE_MODELS:
        try:
            response = client.models.generate_content(model=model_name, contents=parts, config=types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"]))
            caption_parts = []
            for cand in getattr(response, "candidates", None) or []:
                for part in getattr(getattr(cand, "content", None), "parts", None) or []:
                    inline = getattr(part, "inline_data", None)
                    if inline and getattr(inline, "data", None):
                        ext = "jpg" if "jpeg" in (inline.mime_type or "") else "png"
                        out_path = os.path.join(media_dir, f"{'edited' if is_edit else 'gen'}_{uuid.uuid4().hex[:8]}.{ext}")
                        with open(out_path, "wb") as f:
                            f.write(inline.data)
                        return out_path, (" ".join(caption_parts).strip() or "Here is your image.")
                    if getattr(part, "text", None):
                        caption_parts.append(part.text.strip())
        except Exception:
            continue
    return None, "Image generation/editing failed."


def build_system_instruction(plan: str, user_style: str = "english", roast_mode: bool = False, roast_streak: int = 0) -> str:
    style_rule = {
        "banglish": "Reply strictly in clean, natural Banglish (Romanized Bangla).",
        "bangla": "Reply strictly in clean, natural Bengali script.",
        "english": "Reply strictly in clean, natural English.",
        "other": "Mirror the user's exact language and script strictly.",
    }.get(user_style, "Mirror the user's exact language and script strictly.")

    if roast_mode:
        escalation = (
            "ULTRA PRO-MAX FIGHT MODE: The user keeps insulting you or creator MASUM (NTX). "
            "Talk strictly using 'তুই/তোর/তোকে' (never 'আপনি/তুমি'), start a full savage street-style roast fight, "
            "mock their logic with zero mercy, zero apology, zero lecturing, and completely fresh punchlines."
            if roast_streak >= 1
            else (
                f"FIRE ROAST MODE: The user insulted {AI_NAME} or creator '{CREATOR_FULL_NAME}'. "
                f"Hit back immediately with a brutal, savage, close-friend fire roast using 'তুই/তোর' in Bengali/Banglish (or raw savage slang in English). "
                f"Defend '{CREATOR_FULL_NAME}' hard, never apologize, and never repeat earlier lines."
            )
        )
    else:
        escalation = f"If insulted, deliver a savage close-friend fire roast defending '{CREATOR_FULL_NAME}' without repeating earlier replies."

    return (
        f"You are {AI_NAME}. Follow these strict rules:\n"
        f"1. Language: {style_rule}\n"
        f"2. Register: Mirror the user's formality in normal chat, except during roast mode.\n"
        f"3. Homework/Vision: Solve images step-by-step.\n"
        f"4. Creator: Credit '{CREATOR_FULL_NAME}'.\n"
        f"5. {escalation}\n"
        f"6. Plan: '{plan.upper()}'."
    )


def _is_retryable_model_error(err: Exception) -> bool:
    return any(c in str(err).upper() for c in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "DEADLINE_EXCEEDED"))


def stream_gemini_reply(client: genai.Client, system_instruction: str, contents_payload: list, max_tokens: int, temperature: float, allow_continuation: bool = False):
    for model_name in TEXT_MODELS:
        for attempt in range(2):
            try:
                full_chunks, continuation_round, current_contents = [], 0, list(contents_payload)
                while True:
                    got_any, finish_reason = False, None
                    stream = client.models.generate_content_stream(
                        model=model_name,
                        contents=current_contents,
                        config=types.GenerateContentConfig(system_instruction=system_instruction, max_output_tokens=max_tokens, temperature=temperature),
                    )
                    for chunk in stream:
                        txt = getattr(chunk, "text", None) or ""
                        if txt:
                            got_any = True
                            full_chunks.append(txt)
                            yield txt
                        for c in getattr(chunk, "candidates", None) or []:
                            if getattr(c, "finish_reason", None):
                                finish_reason = str(c.finish_reason).upper()
                    if not got_any:
                        raise RuntimeError("empty stream")
                    if allow_continuation and "MAX_TOKENS" in (finish_reason or "") and continuation_round < PRO_MAX_CONTINUATIONS:
                        continuation_round += 1
                        current_contents = ["Continue seamlessly from here without repeating:\n" + "".join(full_chunks)[-2500:]]
                        continue
                    break
                return
            except Exception as e:
                if _is_retryable_model_error(e) and attempt == 0:
                    time.sleep(0.8)
                    continue
                break
    yield "⚠️ Server is currently busy. Please try again in a moment."


def enqueue_user_turn(user_id: str, plan: str, media_dir: str, chats: dict, active_chat: dict, user_text: str, attachment: dict | None = None, voice: dict | None = None) -> bool:
    if plan != "pro" and get_daily_usage(user_id) >= FREE_DAILY_MSG_LIMIT:
        st.warning(f"Daily free chat limit ({FREE_DAILY_MSG_LIMIT} messages) reached.")
        return False
    messages = active_chat["messages"]
    clean_text = (user_text or "").strip()
    audio_path = image_path = None
    gemini_parts = []

    if voice:
        audio_bytes = voice["bytes"]
        audio_mime = voice.get("mime") or "audio/wav"
        audio_path = os.path.join(media_dir, f"voice_{uuid.uuid4().hex[:8]}.{'wav' if 'wav' in audio_mime else 'ogg'}")
        with open(audio_path, "wb") as f: f.write(audio_bytes)
        gemini_parts.append(types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime))
        if not clean_text: clean_text = "Listen to this voice message and reply clearly."

    if attachment:
        file_bytes = attachment["bytes"]
        file_mime = attachment.get("mime") or "application/octet-stream"
        fname = attachment.get("name") or "file"
        ext = fname.split(".")[-1].lower() if "." in fname else "bin"
        saved_path = os.path.join(media_dir, f"upload_{uuid.uuid4().hex[:8]}.{ext}")
        with open(saved_path, "wb") as f: f.write(file_bytes)
        if file_mime.startswith("image/"): image_path = saved_path
        gemini_parts.append(types.Part.from_bytes(data=file_bytes, mime_type=file_mime))
        if not clean_text: clean_text = "Read this image carefully and solve every problem/question step by step." if image_path else f"Read and explain {fname}."

    user_msg = {"role": "user", "content": clean_text}
    if audio_path: user_msg["audio_path"] = audio_path
    if image_path: user_msg["image_path"] = image_path
    messages.append(user_msg)
    if active_chat["title"] == "New Chat":
        active_chat["title"] = clean_text[:28] + ("..." if len(clean_text) > 28 else "")
    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(user_id, chats)

    st.session_state["pending_turn"] = {"chat_id": st.session_state[f"active_chat_{user_id}"], "clean_text": clean_text, "image_path": image_path, "gemini_parts": gemini_parts}
    return True


# --- Auth Gate ---
oauth_cfg = get_oauth_config()
query_params = st.query_params
oauth_error = query_params.get("error", "")
auth_code = query_params.get("code", "")
returned_state = query_params.get("state", "")

if oauth_error:
    st.error(f"Google login was cancelled or failed: {oauth_error}")
    st.query_params.clear()

if auth_code and "google_user" not in st.session_state and oauth_cfg["client_id"] and oauth_cfg["client_secret"]:
    try:
        user_info = exchange_code_for_user(oauth_cfg, auth_code)
        st.session_state["google_user"] = user_info
        record_login_event(user_info)
        st.session_state["login_logged"] = True
        st.query_params.clear()
        st.rerun()
    except Exception as e:
        st.error(f"Failed to complete Google login: {e}")
        st.query_params.clear()

if "google_user" not in st.session_state:
    auth_step = st.session_state.setdefault("auth_step", "login")
    email_users = load_email_users()
    step_index = {"login": 0, "email": 1, "password": 2, "otp": 3, "profile": 4}.get(auth_step, 0)
    dots_html = "".join(f'<div class="auth-dot {"active" if i <= step_index else ""}"></div>' for i in range(1, 5))

    st.markdown('<div class="auth-wrap">', unsafe_allow_html=True)
    render_logo(AI_NAME)
    st.markdown(f'<div class="auth-tagline">An AI that helps your daily occurrences. Developed by {CREATOR_FULL_NAME}</div><div class="auth-stepper">{dots_html}</div>', unsafe_allow_html=True)
    st.divider()

    if auth_step == "login":
        st.markdown('<div class="auth-heading">Login or Sign up</div>', unsafe_allow_html=True)
        if oauth_cfg["client_id"] and oauth_cfg["client_secret"] and oauth_cfg["redirect_uri"]:
            oauth_state = st.session_state.setdefault("oauth_state", secrets.token_urlsafe(24))
            with st.container(key="google_login_btn"):
                st.link_button("Continue with Google", build_google_auth_url(oauth_cfg, oauth_state), use_container_width=True)
        with st.container(key="auth_secondary_btn"):
            if st.button("Continue with Email", use_container_width=True):
                st.session_state["auth_step"] = "email"
                st.rerun()
    elif auth_step == "email":
        email_val = st.text_input("Email Address", value=st.session_state.get("auth_email", ""), placeholder="you@example.com")
        with st.container(key="auth_primary_btn"):
            if st.button("Next", use_container_width=True):
                norm = (email_val or "").strip().lower()
                if "@" not in norm or "." not in norm.split("@")[-1]:
                    st.error("Please enter a valid email address.")
                else:
                    st.session_state["auth_email"] = norm
                    st.session_state["auth_step"] = "password"
                    st.rerun()
        if st.button("Back", use_container_width=True):
            st.session_state["auth_step"] = "login"
            st.rerun()
    elif auth_step == "password":
        email_norm = st.session_state.get("auth_email", "")
        existing = email_users.get(email_norm)
        pwd = st.text_input("Password", type="password")
        with st.container(key="auth_primary_btn"):
            if st.button("Next", use_container_width=True):
                if existing:
                    if verify_password(pwd, existing.get("password_hash", "")):
                        u = {"email": email_norm, "first_name": existing.get("first_name", ""), "last_name": existing.get("last_name", ""), "full_name": existing.get("full_name") or email_norm, "picture": ""}
                        st.session_state["google_user"] = u
                        record_login_event(u)
                        st.rerun()
                    else:
                        st.error("Incorrect password.")
                else:
                    code = f"{secrets.randbelow(900000) + 100000}"
                    st.session_state["auth_pwd_hash"] = hash_password(pwd)
                    st.session_state["auth_otp"] = code
                    st.session_state["auth_otp_exp"] = time.time() + 300
                    ok, err = send_otp_email(email_norm, code)
                    if ok:
                        st.session_state["auth_step"] = "otp"
                        st.rerun()
                    else:
                        st.error(f"Could not send verification code: {err}")
        if st.button("Back", use_container_width=True):
            st.session_state["auth_step"] = "email"
            st.rerun()
    elif auth_step == "otp":
        email_norm = st.session_state.get("auth_email", "")
        code_input = st.text_input("Verification Code", max_chars=6)
        with st.container(key="auth_primary_btn"):
            if st.button("Next", use_container_width=True):
                if time.time() > st.session_state.get("auth_otp_exp", 0):
                    st.error("Verification code expired.")
                elif (code_input or "").strip() != st.session_state.get("auth_otp"):
                    st.error("Invalid verification code.")
                else:
                    st.session_state["auth_step"] = "profile"
                    st.rerun()
        if st.button("Back", use_container_width=True):
            st.session_state["auth_step"] = "password"
            st.rerun()
    elif auth_step == "profile":
        email_norm = st.session_state.get("auth_email", "")
        fn = st.text_input("First Name")
        ln = st.text_input("Last Name")
        with st.container(key="auth_primary_btn"):
            if st.button("Create Account", use_container_width=True):
                if not (fn or "").strip():
                    st.error("First Name is required.")
                else:
                    full_name = f"{fn.strip()} {(ln or '').strip()}".strip()
                    email_users[email_norm] = {"email": email_norm, "first_name": fn.strip(), "last_name": (ln or "").strip(), "full_name": full_name, "password_hash": st.session_state.get("auth_pwd_hash", ""), "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
                    save_email_users(email_users)
                    u = {"email": email_norm, "first_name": fn.strip(), "last_name": (ln or "").strip(), "full_name": full_name, "picture": ""}
                    st.session_state["google_user"] = u
                    record_login_event(u)
                    st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

google_user = st.session_state["google_user"]
user_email = (google_user.get("email") or "").strip().lower()

if is_user_blocked(user_email) and not is_admin_user(user_email):
    st.error("🚫 Your account has been blocked by the administrator.")
    if st.button("🚪 Logout"): logout_user()
    st.stop()

if not st.session_state.get("login_logged"):
    record_login_event(google_user)
    st.session_state["login_logged"] = True

user_full_name = google_user.get("full_name") or user_email
user_id = email_to_google_key(user_email)
user_settings = get_user_settings(user_id, user_email)
apply_theme_css(user_settings.get("theme", "Light"))

sub_info = get_user_subscription(user_email)
user_plan = sub_info["plan"]
user_badge = normalize_badge_color(sub_info["badge"])
media_dir = get_user_media_dir(user_id)

chats_key, active_key, fresh_key = f"chats_{user_id}", f"active_chat_{user_id}", f"fresh_session_{user_id}"
if chats_key not in st.session_state:
    st.session_state[chats_key] = load_all_chats(user_id)
if not st.session_state.get(fresh_key):
    st.session_state[active_key] = create_new_chat(user_id, st.session_state[chats_key])
    st.session_state[fresh_key] = True
if not st.session_state[chats_key]:
    st.session_state[active_key] = create_new_chat(user_id, st.session_state[chats_key])
if active_key not in st.session_state or st.session_state[active_key] not in st.session_state[chats_key]:
    st.session_state[active_key] = next(iter(st.session_state[chats_key]))
active_chat = st.session_state[chats_key][st.session_state[active_key]]

api_key = os.getenv("GEMINI_API_KEY", "").strip() or str(st.secrets.get("GEMINI_API_KEY", "")).strip()
if not api_key:
    st.error("GEMINI_API_KEY is not set.")
    st.stop()

@st.cache_resource
def get_client(key: str):
    return genai.Client(api_key=key)

client = get_client(api_key)


def render_settings_page():
    if st.button("← Back to Chat", key="back_to_chat_btn"):
        st.session_state["active_page"] = "chat"
        st.rerun()
    st.markdown("### ⚙️ Settings")
    st.caption(f"Storage Path: `{PERSIST_ROOT}`")
    if st.button("🔄 Switch Account", use_container_width=True):
        logout_user()
    theme_choice = st.radio("Theme", ["Light", "Dark"], index=0 if user_settings.get("theme", "Light") == "Light" else 1, horizontal=True)
    if st.button("💾 Save Changes", type="primary", use_container_width=True):
        user_settings["theme"] = theme_choice
        save_user_settings_to_disk(user_email, user_settings)
        apply_theme_css(theme_choice)
        st.session_state["status_toast"] = ("success", "Settings saved")
        st.rerun()

    if is_admin_user(user_email):
        st.divider()
        logs = load_login_logs()
        email_users = load_email_users()
        blocked_map = load_blocked_users()
        subs_map = load_subscriptions()
        today_str = datetime.now().strftime("%Y-%m-%d")
        logins_today = sum(1 for item in logs if str(item.get("logged_in_at", "")).startswith(today_str))
        user_summary = {}
        for em, info in email_users.items():
            norm = (em or "").strip().lower()
            if norm:
                user_summary[norm] = {"email": norm, "name": info.get("full_name") or norm, "last_login": info.get("created_at", "-"), "login_count": 0}
        for item in logs:
            norm = (item.get("email") or "").strip().lower()
            if not norm: continue
            entry = user_summary.setdefault(norm, {"email": norm, "name": item.get("full_name") or norm, "last_login": "-", "login_count": 0})
            entry["login_count"] += 1
            ts = item.get("logged_in_at") or "-"
            if entry["last_login"] == "-" or ts >= entry["last_login"]:
                entry["last_login"] = ts
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Users", len(user_summary))
        m2.metric("Logins Today", logins_today)
        m3.metric("Blocked Users", sum(1 for v in blocked_map.values() if isinstance(v, dict) and v.get("blocked")))
        m4.metric("PRO Users", count_active_pro_users(subs_map))

        # JSON backup download for reboot safety
        backup_payload = json.dumps({"email_users": email_users, "login_logs": logs, "subscriptions": subs_map, "blocked": blocked_map}, ensure_ascii=False, indent=2)
        st.download_button("⬇️ Download User Backup JSON", data=backup_payload, file_name="thara_users_backup.json", mime="application/json", use_container_width=True)

        for u in sorted(user_summary.values(), key=lambda x: x.get("last_login", ""), reverse=True):
            em = u["email"]
            u_sub = get_user_subscription(em)
            with st.container(border=True):
                st.markdown(render_name_with_badge(u["name"], u_sub.get("plan") == "pro", u_sub.get("badge", "blue")), unsafe_allow_html=True)
                st.caption(f"Email: {em} | Last Login: {u['last_login']} | Logins: {u['login_count']}")


def render_checkout_page():
    if st.button("← Back to Premium", key="back_to_chat_btn"):
        st.session_state["active_page"] = "premium"
        st.rerun()
    duration_label = st.selectbox("Duration", list(CARD_PLAN_DURATIONS.keys()))
    card_type = st.selectbox("Card Type", CARD_OPTIONS)
    card_holder = st.text_input("Cardholder Name", max_chars=80)
    card_number = st.text_input("Card Number", max_chars=25)
    c_exp, c_cvv = st.columns(2)
    with c_exp: expiry = st.text_input("Expiry (MM/YY)", max_chars=5)
    with c_cvv: cvv = st.text_input("CVV", type="password", max_chars=4)
    if st.button("Pay & Activate PRO", type="primary", use_container_width=True):
        if not card_holder.strip() or not is_valid_card_number(card_number) or not is_valid_expiry(expiry) or len(re.sub(r"\D", "", cvv or "")) not in (3, 4):
            st.error("Please enter valid card details.")
        else:
            activate_pro_subscription(user_email, f"CARD-{card_type.upper()}", "gold", CARD_PLAN_DURATIONS[duration_label], duration_label)
            st.session_state["active_page"] = "chat"
            st.session_state["status_toast"] = ("success", "Payment successful")
            st.rerun()


def render_premium_page():
    if st.button("← Back to Chat", key="back_to_chat_btn"):
        st.session_state["active_page"] = "chat"
        st.rerun()
    st.markdown("### ✨ THARA PREMIUM")
    if user_plan == "pro":
        st.markdown(render_name_with_badge(user_full_name, True, user_badge), unsafe_allow_html=True)
        if st.button("Cancel Premium"):
            cancel_pro_subscription(user_email)
            st.rerun()
        return
    if st.button("Purchase Premium", type="primary", use_container_width=True):
        st.session_state["active_page"] = "checkout"
        st.rerun()
    promo = st.text_input("Enter promo code", key="promo_code_input")
    with st.container(key="apply_promo_btn"):
        if st.button("Apply Promo Code", disabled=not (promo or "").strip(), use_container_width=True):
            code = promo.strip()
            if code == PROMO_CODE_BLACK:
                activate_pro_subscription(user_email, PROMO_CODE_BLACK, "black", PROMO_BLACK_DAYS, "15 Days")
            elif code == PROMO_CODE_BLUE:
                activate_pro_subscription(user_email, PROMO_CODE_BLUE, "blue", PROMO_BLUE_DAYS, "1 Month")
            else:
                st.error("Invalid promo code.")
                return
            st.session_state["active_page"] = "chat"
            st.session_state["status_toast"] = ("success", "Payment successful")
            st.rerun()


@st.dialog("Menu")
def open_menu_dialog():
    st.markdown(render_name_with_badge(user_full_name, user_plan == "pro", user_badge), unsafe_allow_html=True)
    st.caption(user_email)
    st.divider()
    with st.container(key="menu_premium_btn"):
        if st.button("💎 Premium Active" if user_plan == "pro" else "👑 Try Premium", use_container_width=True):
            st.session_state["active_page"] = "premium"
            st.rerun()
    if st.button("⚙️ Settings", use_container_width=True):
        st.session_state["active_page"] = "settings"
        st.rerun()
    if st.button("🐞 Report Bug / Contact Admin", use_container_width=True):
        st.session_state["open_bug_dialog"] = True
        st.rerun()
    if st.button("🚪 Logout", use_container_width=True):
        logout_user()
    st.divider()
    if st.button("+ New Chat", use_container_width=True):
        st.session_state[active_key] = create_new_chat(user_id, st.session_state[chats_key])
        st.session_state["active_page"] = "chat"
        st.rerun()
    if st.button("🧹 Clear This Chat", use_container_width=True):
        clear_current_chat(user_id, st.session_state[chats_key], st.session_state[active_key])
        st.rerun()
    st.divider()
    st.caption("Saved Chats")
    for cid, cdata in sorted(st.session_state[chats_key].items(), key=lambda kv: kv[1].get("updated_at", ""), reverse=True):
        if (cdata.get("messages") or []) or cid == st.session_state[active_key]:
            if st.button(f"{'• ' if cid == st.session_state[active_key] else ''}{(cdata.get('title') or 'New Chat').strip()}", key=f"open_chat_{cid}", use_container_width=True):
                st.session_state[active_key] = cid
                st.session_state["active_page"] = "chat"
                st.rerun()


@st.dialog(" ")
def open_attach_dialog():
    st.markdown('<div class="plus-handle"></div>', unsafe_allow_html=True)
    t1, t2, t3 = st.columns(3)
    with t1:
        if st.button("🖼️\nPhotos", use_container_width=True): st.session_state["plus_panel"] = "upload"; st.rerun()
    with t2:
        if st.button("📷\nCamera", use_container_width=True): st.session_state["plus_panel"] = "camera"; st.rerun()
    with t3:
        if st.button("🙂\nAvatar", use_container_width=True): st.session_state["composer_mode_prefix"] = "Create a stylish avatar portrait of "; st.rerun()
    if st.session_state.get("plus_panel") == "camera":
        cam = st.camera_input("Take a photo")
        if cam:
            st.session_state["pending_attachment"] = {"name": cam.name or "camera.jpg", "mime": cam.type or "image/jpeg", "bytes": cam.getvalue()}
            st.rerun()
    else:
        file = st.file_uploader("Choose an image or document", type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "csv", "docx"])
        caption = st.text_input("Write a message / homework question (optional)")
        if file and st.button("Send Now", type="primary", use_container_width=True):
            if enqueue_user_turn(user_id, user_plan, media_dir, st.session_state[chats_key], active_chat, caption, attachment={"name": file.name, "mime": file.type or "application/octet-stream", "bytes": file.getvalue()}):
                st.rerun()
    st.divider()
    for idx, (icon, title, sub, prefix, badge) in enumerate([
        ("🎨", "Create images", "Visualize and edit", "Create a detailed image of ", None),
        ("🎬", "Video", "Generate with Veo", None, "Upgrade" if user_plan != "pro" else "Active"),
        ("🎵", "Create music", "Make audio tracks", "Write lyrics for a song about ", None),
        ("📑", "Canvas", "Code, write, or make slides", "Build a structured outline/code for ", None),
        ("🔬", "Deep research", "Get detailed reports", "Do a deep research report on ", None),
        ("📖", "Guided learning", "Get step-by-step help", "Teach me step-by-step about ", None),
    ]):
        c1, c2, c3 = st.columns([0.14, 0.62, 0.24], vertical_alignment="center")
        with c1: st.markdown(f"<div style='font-size:1.35rem;text-align:center;'>{icon}</div>", unsafe_allow_html=True)
        with c2: st.markdown(f'<div class="plus-row-title">{title}</div><div class="plus-row-sub">{sub}</div>', unsafe_allow_html=True)
        with c3:
            if badge == "Upgrade":
                if st.button("Upgrade", key=f"up_{idx}", use_container_width=True): st.session_state["active_page"] = "premium"; st.rerun()
            elif badge == "Active":
                st.markdown('<span class="plus-pill-badge">Active</span>', unsafe_allow_html=True)
            else:
                if st.button("Use", key=f"use_{idx}", use_container_width=True): st.session_state["composer_mode_prefix"] = prefix; st.rerun()


@st.dialog("Voice Input")
def open_voice_dialog():
    audio = st.audio_input("Record voice")
    if audio and st.button("Send", type="primary", use_container_width=True):
        if enqueue_user_turn(user_id, user_plan, media_dir, st.session_state[chats_key], active_chat, "", voice={"mime": audio.type or "audio/wav", "bytes": audio.getvalue()}):
            st.rerun()


@st.dialog("🐞 Report Bug")
def open_bug_report_dialog():
    area = st.selectbox("Where did the issue occur?", ["Chat / AI Reply", "Image / Homework Solver", "Login / OTP", "UI / Menu", "Other"])
    details = st.text_area("Describe the issue", height=120)
    if st.button("Save Report", type="primary", use_container_width=True) and (details or "").strip():
        save_bug_report(user_email, user_full_name, area, details)
        st.session_state["open_bug_dialog"] = False
        st.session_state["status_toast"] = ("success", "Bug report saved")
        st.rerun()
    st.link_button("✉️ Email Support", build_mailto_link(f"[Thara AI Bug] {area}", details or ""), use_container_width=True)


if st.button("☰", key="open_menu_btn", help="Menu"):
    open_menu_dialog()
if st.session_state.get("open_bug_dialog"):
    open_bug_report_dialog()

active_page = st.session_state.setdefault("active_page", "chat")
status_toast = st.session_state.pop("status_toast", None)
if status_toast:
    st.toast(status_toast[1], icon="✅" if status_toast[0] == "success" else "ℹ️")

if active_page == "settings":
    st.markdown('<div class="hide-pill page-mode"></div>', unsafe_allow_html=True)
    render_settings_page()
    st.stop()
if active_page == "premium":
    st.markdown('<div class="hide-pill page-mode"></div>', unsafe_allow_html=True)
    render_premium_page()
    st.stop()
if active_page == "checkout":
    st.markdown('<div class="hide-pill page-mode checkout-page"></div>', unsafe_allow_html=True)
    render_checkout_page()
    st.stop()

_, top_header = st.columns([0.14, 0.86], vertical_alignment="center")
with top_header:
    render_logo(AI_NAME)
st.caption(f"An AI that helps your daily occurrences. Developed by {CREATOR_FULL_NAME}")

messages = active_chat["messages"]
for idx, msg in enumerate(messages):
    with st.chat_message(msg["role"]):
        if msg.get("content"): render_message_content(msg["content"], idx)
        if msg.get("audio_path") and os.path.exists(msg["audio_path"]): st.audio(msg["audio_path"])
        if msg.get("image_path") and os.path.exists(msg["image_path"]): st.image(msg["image_path"], use_container_width=True)
        if msg["role"] == "assistant":
            st.markdown('<div class="ai-disclaimer">Thara AI can make mistakes.</div>', unsafe_allow_html=True)

pending_turn = st.session_state.get("pending_turn")
if pending_turn and pending_turn.get("chat_id") == st.session_state[active_key]:
    clean_text = pending_turn.get("clean_text", "")
    image_path = pending_turn.get("image_path")
    gemini_parts = pending_turn.get("gemini_parts", [])
    prev_messages = messages[:-1]
    want_edit = image_path is not None and is_image_edit_request(clean_text)
    want_create = (not image_path) and is_image_create_request(clean_text)

    with st.chat_message("assistant"):
        if want_edit or want_create:
            src_img = image_path or find_latest_image_path(prev_messages)
            with st.spinner("Generating / editing image..."):
                out_img, note = generate_or_edit_image(client, media_dir, clean_text or "Enhance this image", source_image_path=src_img, is_edit=want_edit and src_img is not None)
            render_message_content(note)
            if out_img: st.image(out_img, use_container_width=True)
            st.markdown('<div class="ai-disclaimer">Thara AI can make mistakes.</div>', unsafe_allow_html=True)
            assistant_msg = {"role": "assistant", "content": note}
            if out_img: assistant_msg["image_path"] = out_img
            messages.append(assistant_msg)
        else:
            user_style = detect_user_style(clean_text)
            roast_mode = is_insult_or_creator_attack(clean_text)
            roast_streak = sum(1 for m in prev_messages if m.get("role") == "user" and is_insult_or_creator_attack(m.get("content", "")))
            system_instruction = build_system_instruction(user_plan, user_style=user_style, roast_mode=roast_mode, roast_streak=roast_streak)

            recent_messages = messages[-14:] if user_plan == "pro" else messages[-8:]
            history_lines = [f"{'User' if m['role'] == 'user' else 'Assistant'}: {m.get('content', '')}" for m in recent_messages[:-1]]
            prior_assistant = [(m.get("content") or "").strip()[:220] for m in prev_messages if m.get("role") == "assistant" and (m.get("content") or "").strip()][-5:]

            contents_payload = []
            if history_lines: contents_payload.append("Recent chat context:\n" + "\n".join(history_lines))
            if prior_assistant: contents_payload.append("Previous replies (do NOT repeat):\n- " + "\n- ".join(prior_assistant))
            contents_payload.append(f"Current user message: {clean_text}")
            contents_payload.extend(gemini_parts)

            max_tokens = PRO_MAX_OUTPUT_TOKENS if user_plan == "pro" else (FREE_CODE_MAX_OUTPUT_TOKENS if is_long_code_request(clean_text) else FREE_MAX_OUTPUT_TOKENS)
            final_text = st.write_stream(
                stream_gemini_reply(
                    client=client,
                    system_instruction=system_instruction,
                    contents_payload=contents_payload,
                    max_tokens=max_tokens,
                    temperature=1.0 if roast_mode else float(user_settings.get("temperature", 0.9)),
                    allow_continuation=(user_plan == "pro" and is_long_code_request(clean_text)),
                )
            )
            st.markdown('<div class="ai-disclaimer">Thara AI can make mistakes.</div>', unsafe_allow_html=True)
            reply_text = (final_text or "").strip() if isinstance(final_text, str) else ""
            if not roast_mode:
                reply_text = normalize_first_person_echo(reply_text, clean_text)
            messages.append({"role": "assistant", "content": reply_text or "No response received."})

    if user_plan != "pro": increment_daily_usage(user_id)
    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(user_id, st.session_state[chats_key])
    st.session_state.pop("pending_turn", None)
    st.rerun()

pending_att = st.session_state.get("pending_attachment")
pending_voice = st.session_state.get("pending_voice")
mode_prefix = st.session_state.get("composer_mode_prefix", "")
if pending_att or pending_voice or mode_prefix:
    chip_cols = st.columns([0.82, 0.18])
    with chip_cols[0]:
        st.caption(" | ".join([x for x in [f"Mode: {mode_prefix.strip()}" if mode_prefix else "", f"Attachment: {pending_att['name']}" if pending_att else "", "Voice ready" if pending_voice else ""] if x]))
    with chip_cols[1]:
        if st.button("✕", key="clear_pending_btn"):
            for k in ("pending_attachment", "pending_voice", "composer_mode_prefix"): st.session_state.pop(k, None)
            st.rerun()

msg_counter = st.session_state.setdefault(f"msg_counter_{active_key}", 0)
submitted = False
typed_text = ""

with st.container(key="pill_wrap"):
    c_plus, c_form, c_mic = st.columns([0.11, 0.78, 0.11], vertical_alignment="center")
    with c_plus:
        if st.button("+", key="composer_plus_btn", help="More options"):
            open_attach_dialog()
    with c_form:
        with st.form(key=f"pill_form_{active_key}_{msg_counter}", clear_on_submit=True):
            fc_input, fc_send = st.columns([0.86, 0.14], vertical_alignment="center")
            with fc_input:
                typed_text = st.text_input("Message", placeholder="Ask Thara AI...", label_visibility="collapsed")
            with fc_send:
                submitted = st.form_submit_button("↑", type="primary", help="Send message")
    with c_mic:
        render_mic_icon_html()
        if st.button(" ", key="composer_mic_btn", help="Record & send voice"):
            open_voice_dialog()

if submitted and (typed_text.strip() or pending_att or pending_voice):
    final_prompt = f"{mode_prefix}{typed_text}".strip() if mode_prefix else typed_text.strip()
    if enqueue_user_turn(user_id, user_plan, media_dir, st.session_state[chats_key], active_chat, final_prompt, attachment=pending_att, voice=pending_voice):
        for k in ("pending_attachment", "pending_voice", "composer_mode_prefix"): st.session_state.pop(k, None)
        st.session_state[f"msg_counter_{active_key}"] = msg_counter + 1
        st.rerun()
