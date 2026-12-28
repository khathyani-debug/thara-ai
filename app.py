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

HISTORY_DIR = "chat_histories"
MEDIA_DIR = "chat_media"
USAGE_DIR = "user_usage"
EMAIL_USERS_FILE = os.path.join(USAGE_DIR, "email_users.json")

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

FREE_DAILY_MSG_LIMIT = 70
FREE_MAX_OUTPUT_TOKENS = 1600
FREE_CODE_MAX_OUTPUT_TOKENS = 1200
PRO_MAX_OUTPUT_TOKENS = 65536
PRO_MAX_CONTINUATIONS = 25

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

TEXT_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-2.5-flash",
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
        padding-top: 3.4rem !important;
        padding-bottom: 9.2rem !important;
        max-width: 980px !important;
    }

    .page-mode .block-container {
        padding-top: 2.8rem !important;
        padding-bottom: 2.2rem !important;
    }

    .login-heading {
        font-size: 1.75rem;
        font-weight: 800;
        letter-spacing: 0.02em;
        margin: 0.8rem 0 0.25rem 0;
        line-height: 1.25;
    }
    .login-subtitle {
        font-size: 0.98rem;
        font-weight: 600;
        opacity: 0.85;
        margin: 0 0 1rem 0;
    }
    .st-key-google_login_btn a,
    .st-key-google_login_btn button {
        background: linear-gradient(135deg, #2563eb, #1d4ed8) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 14px !important;
        padding: 0.72rem 1.2rem !important;
        font-size: 1.02rem !important;
        font-weight: 700 !important;
        box-shadow: 0 8px 22px rgba(37, 99, 235, 0.35) !important;
    }

    .hide-pill .st-key-pill_wrap {
        display: none !important;
    }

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
    }

    /* Gemini-like clean menu dialog while keeping original actions */
    [data-testid="stDialog"] > div > div {
        border-radius: 28px !important;
        padding: 0.75rem 0.65rem 1rem 0.65rem !important;
        background: #ffffff !important;
        color: #111827 !important;
        box-shadow: 0 24px 64px rgba(15, 23, 42, 0.22) !important;
    }
    [data-testid="stDialog"] [data-testid="stDialogHeader"] {
        padding-bottom: 0.15rem !important;
    }
    .gemini-menu-brand {
        font-size: 1.45rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        margin: 0;
        color: #111827;
    }
    .gemini-menu-meta {
        font-size: 0.88rem;
        color: #6b7280;
        margin: 0.15rem 0 0.75rem 0;
    }
    .gemini-section-label {
        font-size: 0.9rem;
        font-weight: 600;
        color: #4b5563;
        margin: 0.5rem 0 0.35rem 0;
    }
    [data-testid="stDialog"] .st-key-gemini_chat_list button {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        text-align: left !important;
        justify-content: flex-start !important;
        padding: 0.62rem 0.85rem !important;
        border-radius: 16px !important;
        font-weight: 500 !important;
        color: #1f2937 !important;
    }
    [data-testid="stDialog"] .st-key-gemini_chat_list button:hover {
        background: #f1f5f9 !important;
    }
    .gemini-footer-row {
        margin-top: 0.5rem;
    }
    .gemini-footer-row [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 0.5rem !important;
    }
    .gemini-footer-row [data-testid="stColumn"] {
        min-width: 0 !important;
    }
    .st-key-menu_settings_icon button {
        width: 2.9rem !important;
        height: 2.9rem !important;
        border-radius: 999px !important;
        background: #f1f5f9 !important;
        color: #111827 !important;
        border: none !important;
        padding: 0 !important;
    }
    .st-key-menu_upgrade_btn button {
        border-radius: 999px !important;
        height: 2.9rem !important;
        background: #f1f5f9 !important;
        color: #111827 !important;
        border: none !important;
        font-weight: 700 !important;
        white-space: nowrap !important;
    }
    .st-key-menu_chat_btn button {
        border-radius: 999px !important;
        height: 2.9rem !important;
        background: #1a73e8 !important;
        color: #ffffff !important;
        border: none !important;
        font-weight: 700 !important;
        white-space: nowrap !important;
    }

    .st-key-back_to_chat_btn button {
        border-radius: 12px !important;
        font-weight: 800 !important;
        font-size: 0.95rem !important;
        padding: 0.45rem 0.95rem !important;
        background: linear-gradient(135deg, #0f172a, #1e293b) !important;
        color: #ffffff !important;
        border: 1px solid rgba(148, 163, 184, 0.45) !important;
    }

    .st-key-apply_promo_btn button:not(:disabled) {
        background: linear-gradient(135deg, #dc2626, #b91c1c) !important;
        color: #ffffff !important;
        border: none !important;
    }

    [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessageAvatarAssistant"] {
        display: none !important;
    }

    [data-testid="stChatMessage"] {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 0.35rem 0 !important;
        gap: 0 !important;
        width: 100% !important;
        display: flex !important;
    }

    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
        justify-content: flex-end !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
        display: inline-block !important;
        background: rgba(148, 163, 184, 0.16) !important;
        border: 1px solid rgba(148, 163, 184, 0.25) !important;
        border-radius: 16px 16px 4px 16px !important;
        padding: 0.58rem 0.95rem !important;
        margin-left: auto !important;
        max-width: 85% !important;
        width: fit-content !important;
        text-align: right !important;
        font-size: 1rem !important;
        font-weight: 600 !important;
    }

    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
        justify-content: flex-start !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] {
        display: block !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
        margin-right: auto !important;
        max-width: 94% !important;
        text-align: left !important;
        font-size: 1rem !important;
    }

    .ai-disclaimer {
        font-size: 0.78rem;
        color: #6b7280;
        margin-top: 0.25rem;
        margin-bottom: 0.2rem;
        text-align: left;
    }

    .pro-name-row {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 1.02rem;
        font-weight: 700;
        margin: 0.15rem 0;
    }
    .verified-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 20px;
        height: 20px;
    }
    .verified-badge svg {
        width: 20px;
        height: 20px;
    }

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
        font-size: 1rem !important;
        height: 2.5rem !important;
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


def apply_theme_css(theme_mode: str) -> None:
    if theme_mode == "Dark":
        st.markdown(
            """
            <style>
            .stApp { background-color: #0e1117 !important; color: #f3f4f6 !important; }
            .st-key-pill_wrap { background: #1e1f22 !important; border-color: rgba(255,255,255,0.14) !important; }
            .st-key-pill_wrap input { color: #f9fafb !important; }
            [data-testid="stDialog"] > div > div { background: #16181d !important; color: #f3f4f6 !important; }
            .gemini-menu-brand { color: #f9fafb !important; }
            [data-testid="stDialog"] .st-key-gemini_chat_list button { color: #e5e7eb !important; }
            [data-testid="stDialog"] .st-key-gemini_chat_list button:hover { background: #242832 !important; }
            .st-key-menu_settings_icon button,
            .st-key-menu_upgrade_btn button { background: #262930 !important; color: #f3f4f6 !important; }
            </style>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <style>
            .stApp { background-color: #ffffff !important; color: #111827 !important; }
            .st-key-pill_wrap { background: #f4f6f9 !important; border-color: rgba(15,23,42,0.08) !important; }
            .st-key-pill_wrap input { color: #111827 !important; }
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


def render_message_content(text: str, msg_idx: int = 0) -> None:
    if not text:
        return
    st.markdown(text)
    code_blocks = re.findall(r"```(?:[a-zA-Z0-9_-]+)?\n(.*?)```", text, flags=re.DOTALL)
    if code_blocks:
        joined_code = "\n\n".join(b.strip() for b in code_blocks)
        with st.expander("📋 Copy Code", expanded=False):
            st.code(joined_code)


def get_default_settings() -> dict:
    return {"theme": "Light", "temperature": 0.8}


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


def load_email_users() -> dict:
    os.makedirs(USAGE_DIR, exist_ok=True)
    if not os.path.exists(EMAIL_USERS_FILE):
        return {}
    try:
        with open(EMAIL_USERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_email_users(users: dict) -> None:
    os.makedirs(USAGE_DIR, exist_ok=True)
    with open(EMAIL_USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    if "$" not in (stored or ""):
        return False
    salt, expected = stored.split("$", 1)
    return secrets.compare_digest(hash_password(password, salt).split("$", 1)[1], expected)


def send_otp_email(to_email: str, code: str) -> tuple[bool, str]:
    api_key = str(st.secrets.get("RESEND_API_KEY", "") or os.getenv("RESEND_API_KEY", "")).strip()
    if not api_key:
        return False, "RESEND_API_KEY is not configured."
    try:
        resp = requests.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": f"{AI_NAME} <onboarding@resend.dev>",
                "to": [to_email],
                "subject": f"{code} is your {AI_NAME} verification code",
                "html": (
                    f"<div style='font-family:Inter,Arial,sans-serif;padding:24px;background:#0b1020;color:#f8fafc;border-radius:16px'>"
                    f"<h2 style='margin:0 0 8px 0'>{AI_NAME}</h2>"
                    f"<p style='color:#cbd5e1;margin:0 0 16px 0'>Enter this verification code to continue:</p>"
                    f"<div style='font-size:30px;font-weight:800;letter-spacing:8px;padding:14px 18px;background:#16203a;border-radius:12px;display:inline-block'>{code}</div>"
                    f"<p style='color:#94a3b8;font-size:12px;margin:16px 0 0 0'>Expires in 5 minutes.</p>"
                    f"</div>"
                ),
            },
            timeout=20,
        )
        if resp.status_code in (200, 201):
            return True, ""
        return False, resp.text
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
    normalized = (email or "").strip().lower()
    return normalized == ADMIN_SUPPORT_EMAIL.lower() or normalized in get_admin_emails()


def get_blocked_users_file() -> str:
    os.makedirs(USAGE_DIR, exist_ok=True)
    return os.path.join(USAGE_DIR, "blocked_users.json")


def load_blocked_users() -> dict:
    path = get_blocked_users_file()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def is_user_blocked(email: str) -> bool:
    normalized = (email or "").strip().lower()
    entry = load_blocked_users().get(normalized)
    return isinstance(entry, dict) and bool(entry.get("blocked", False))


def set_user_blocked(email: str, blocked: bool, reason: str = "Blocked by admin") -> None:
    normalized = (email or "").strip().lower()
    if not normalized:
        return
    path = get_blocked_users_file()
    blocked_map = load_blocked_users()
    blocked_map[normalized] = {
        "blocked": bool(blocked),
        "reason": reason if blocked else "",
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(blocked_map, f, ensure_ascii=False, indent=2)


def get_bug_reports_file() -> str:
    os.makedirs(USAGE_DIR, exist_ok=True)
    return os.path.join(USAGE_DIR, "bug_reports.json")


def load_bug_reports() -> list[dict]:
    path = get_bug_reports_file()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_bug_report(reporter_email: str, reporter_name: str, area: str, details: str) -> dict:
    reports = load_bug_reports()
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
    with open(get_bug_reports_file(), "w", encoding="utf-8") as f:
        json.dump(reports, f, ensure_ascii=False, indent=2)
    return entry


def set_bug_report_status(report_id: str, status: str) -> None:
    reports = load_bug_reports()
    for item in reports:
        if item.get("id") == report_id:
            item["status"] = status
            item["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(get_bug_reports_file(), "w", encoding="utf-8") as f:
        json.dump(reports, f, ensure_ascii=False, indent=2)


def build_mailto_link(subject: str, body: str) -> str:
    params = urlencode({"subject": subject, "body": body})
    return f"mailto:{ADMIN_SUPPORT_EMAIL}?{params}"


def get_subscriptions_file() -> str:
    os.makedirs(USAGE_DIR, exist_ok=True)
    return os.path.join(USAGE_DIR, "subscriptions.json")


def load_subscriptions() -> dict:
    path = get_subscriptions_file()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {}


def get_user_subscription(email: str) -> dict:
    normalized = (email or "").strip().lower()
    if not normalized:
        return {"plan": "free", "badge": "black", "expired": False}
    subs = load_subscriptions()
    entry = subs.get(normalized)
    if isinstance(entry, dict) and entry.get("plan") == "pro":
        expires_raw = entry.get("expires_at")
        if expires_raw:
            try:
                if datetime.now() >= datetime.fromisoformat(expires_raw):
                    return {"plan": "free", "badge": "black", "expired": True}
            except Exception:
                pass
        badge = entry.get("badge") or "black"
        return {"plan": "pro", "badge": badge, "expired": False}
    return {"plan": "free", "badge": "black", "expired": False}


def get_effective_plan(email: str, sub_info: dict) -> str:
    if is_admin_user(email):
        return "pro"
    return sub_info.get("plan", "free")


def activate_pro_subscription(email: str, source: str, badge_color: str, duration_days: int, duration_label: str) -> None:
    normalized = (email or "").strip().lower()
    path = get_subscriptions_file()
    subs = load_subscriptions()
    now = datetime.now()
    subs[normalized] = {
        "plan": "pro",
        "badge": badge_color,
        "source": source,
        "duration_days": duration_days,
        "duration_label": duration_label,
        "activated_at": now.isoformat(),
        "expires_at": (now + timedelta(days=duration_days)).isoformat(),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(subs, f, ensure_ascii=False, indent=2)


def cancel_pro_subscription(email: str) -> None:
    normalized = (email or "").strip().lower()
    path = get_subscriptions_file()
    subs = load_subscriptions()
    subs[normalized] = {"plan": "free", "cancelled_at": datetime.now().isoformat()}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(subs, f, ensure_ascii=False, indent=2)


def is_valid_card_number(card_num: str) -> bool:
    digits = re.sub(r"\D", "", card_num or "")
    return 13 <= len(digits) <= 19


def is_valid_expiry(expiry: str) -> bool:
    match = re.match(r"^(0[1-9]|1[0-2])/(\d{2})$", (expiry or "").strip())
    if not match:
        return False
    month, year = int(match.group(1)), 2000 + int(match.group(2))
    now = datetime.now()
    return (year > now.year) or (year == now.year and month >= now.month)


def sanitize_user_id(raw_uid: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "", (raw_uid or "").strip())
    return cleaned[:32] or "guest"


def email_to_google_key(email: str) -> str:
    normalized = (email or "").strip().lower()
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    return f"g_{digest}"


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
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"date": today, "count": current}, f, ensure_ascii=False, indent=2)
    return current


def get_history_file(user_key: str) -> str:
    os.makedirs(HISTORY_DIR, exist_ok=True)
    safe = sanitize_user_id(user_key)
    return os.path.join(HISTORY_DIR, f"{safe}.json") if user_key.startswith("g_") else os.path.join(HISTORY_DIR, f"user_{safe}.json")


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


def save_all_chats(user_key: str, chats: dict) -> None:
    path = get_history_file(user_key)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(chats, f, ensure_ascii=False, indent=2)


def create_new_chat(user_key: str, chats: dict) -> str:
    chat_id = str(uuid.uuid4())[:8]
    chats[chat_id] = {
        "title": "New Chat",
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
    access_token = token_resp.json().get("access_token")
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
    full_name = str(info.get("name") or "").strip() or f"{first_name} {last_name}".strip() or email.split("@")[0]

    return {
        "email": email,
        "first_name": first_name,
        "last_name": last_name,
        "full_name": full_name,
        "picture": str(info.get("picture") or "").strip(),
    }


def record_login_event(user_info: dict) -> None:
    os.makedirs(USAGE_DIR, exist_ok=True)
    log_path = os.path.join(USAGE_DIR, "login_logs.json")
    logs = []
    if os.path.exists(log_path):
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    logs = data
        except Exception:
            logs = []

    email = (user_info.get("email") or "").strip().lower()
    logs.append({
        "user_key": email_to_google_key(email),
        "email": email,
        "full_name": user_info.get("full_name", ""),
        "logged_in_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })

    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)


def load_login_logs() -> list[dict]:
    log_path = os.path.join(USAGE_DIR, "login_logs.json")
    if not os.path.exists(log_path):
        return []
    try:
        with open(log_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def render_admin_stats(current_user_email: str) -> None:
    if not is_admin_user(current_user_email):
        return

    logs = load_login_logs()
    subs = load_subscriptions()
    blocked_map = load_blocked_users()
    reports = load_bug_reports()

    user_stats: dict[str, dict] = {}
    for row in logs:
        email = (row.get("email") or "").strip().lower()
        if not email:
            continue
        info = user_stats.setdefault(
            email,
            {
                "email": email,
                "full_name": row.get("full_name") or email,
                "logins": 0,
                "last_login": row.get("logged_in_at", ""),
            },
        )
        info["logins"] += 1
        if row.get("logged_in_at", "") >= info["last_login"]:
            info["last_login"] = row.get("logged_in_at", "")
            if row.get("full_name"):
                info["full_name"] = row.get("full_name")

    pro_count = sum(1 for v in subs.values() if isinstance(v, dict) and v.get("plan") == "pro")
    blocked_count = sum(1 for v in blocked_map.values() if isinstance(v, dict) and v.get("blocked"))

    st.divider()
    st.markdown("### 📊 Admin Analytics")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Unique Users", len(user_stats))
    c2.metric("Total Logins", len(logs))
    c3.metric("Active PRO", pro_count)
    c4.metric("Blocked", blocked_count)

    open_reports = [r for r in reports if r.get("status") != "Resolved"]
    with st.expander(f"🐞 Bug Reports ({len(open_reports)} open / {len(reports)} total)", expanded=bool(open_reports)):
        for r_idx, rep in enumerate(reversed(reports[-30:])):
            rep_id = rep.get("id", "")
            st.markdown(f"**[{rep.get('status', 'Open')}] {rep.get('area', 'Other')}** • `{rep.get('email', '')}`")
            st.write(rep.get("details", ""))
            if rep.get("status") != "Resolved":
                if st.button("Resolve", key=f"resolve_bug_{r_idx}_{rep_id}"):
                    set_bug_report_status(rep_id, "Resolved")
                    st.rerun()


def logout_user() -> None:
    for k in [k for k in st.session_state.keys() if k.startswith(("chats_", "active_chat_", "settings_"))]:
        del st.session_state[k]
    for k in [
        "google_user", "login_logged", "oauth_state", "pending_attachment", "pending_voice",
        "pending_turn", "confirm_clear_all_history", "active_page", "status_toast", "open_bug_dialog",
        "auth_step", "auth_email", "auth_pwd_hash", "auth_otp", "auth_otp_exp",
    ]:
        st.session_state.pop(k, None)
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
    if any(k in lowered for k in ("solve", "homework", "chemistry", "physics", "math", "রসায়ন", "বাড়ির কাজ", "সমাধান", "ব্যাখ্যা")):
        return False
    patterns = [
        r"\b(retouch|upscale|colorize|remove background|change background)\b",
        r"\b(edit|enhance|fix)\b.*\b(image|photo|picture)\b",
        r"(রিটাচ|কালার|ব্যাকগ্রাউন্ড).*(ছবি|ইমেজ)?",
    ]
    return any(re.search(p, lowered) for p in patterns)


def find_latest_image_path(messages: list) -> str | None:
    for msg in reversed(messages):
        p = msg.get("image_path")
        if p and os.path.exists(p):
            return p
    return None


def detect_user_style(text: str) -> str:
    raw = (text or "").strip()
    if not raw:
        return "banglish"
    if re.search(r"[\u0980-\u09FF]", raw):
        return "bangla"
    if re.search(r"[^\x00-\x7F]", raw):
        return "other"

    tokens = re.findall(r"[a-zA-Z']+", raw.lower())
    banglish_markers = {
        "ami", "tumi", "tui", "tor", "tomar", "toke", "amar", "amader", "apni",
        "ki", "kemon", "acho", "achen", "koris", "korcho", "korbo", "korbi", "koro",
        "dibo", "dibis", "nah", "na", "kintu", "ekdom", "bhalo", "valo", "khub",
        "onek", "keno", "kothay", "kokhon", "ke", "kar", "nam", "creator", "bol",
    }
    if any(t in banglish_markers for t in tokens):
        return "banglish"
    return "english"


def normalize_first_person_echo(text: str, user_text: str) -> str:
    if not text:
        return text
    u = (user_text or "").lower()
    if not any(k in u for k in ("tor ", "tomar ", "tumi ", "tui ", "তোর ", "তোমার ", "তুমি ", "তুই ")):
        return text
    out = re.sub(r"(?im)^(tor|tomar)\b", "Amar", text)
    out = re.sub(r"(?m)^(তোর|তোমার)\b", "আমার", out)
    return out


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
        mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(ext, "image/png")
        parts.append(types.Part.from_bytes(data=src_bytes, mime_type=mime))
        parts.append(f"Professionally edit this image according to: {prompt}.")
    else:
        parts.append(f"Generate a high-resolution, professional image for: {prompt}.")

    for model_name in IMAGE_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=parts,
                config=types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"]),
            )
            caption_parts = []
            for cand in getattr(response, "candidates", None) or []:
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
                        note = " ".join(caption_parts).strip() or ("Edited your image." if is_edit else "Here is your image.")
                        return out_path, note
                    txt = getattr(part, "text", None)
                    if txt:
                        caption_parts.append(txt.strip())
        except Exception:
            continue
    return None, "Image generation/editing failed."


def build_system_instruction(
    plan: str,
    user_style: str = "banglish",
    is_creator_admin: bool = False,
    user_name: str = "",
) -> str:
    style_rule = {
        "banglish": "Reply strictly in clean, natural Banglish (Romanized Bangla).",
        "bangla": "Reply strictly in clean, natural Bengali script.",
        "english": "Reply strictly in clean, typo-free English.",
        "other": "Mirror the user's exact language and script strictly.",
    }.get(user_style, "Mirror the user's exact language and script strictly.")

    if is_creator_admin:
        creator_rule = (
            f"4. **Creator / Admin Recognition:** The current authenticated user ({user_name or ADMIN_SUPPORT_EMAIL}) IS your Creator and Admin. "
            f"Treat them with highest priority, warmth, and respectful honor matching their tone. "
            f"If they ask who your creator is, respectfully state that they are your creator (e.g., in Bangla: 'আপনিই আমার ক্রিয়েটর'; in Banglish: 'Apni-i amar creator'; in English: 'You are my creator')."
        )
    else:
        creator_rule = (
            f"4. **Self-Reference & Creator Praise:** Treat 'tor/tomar/তোর/তোমার/you' aimed at the assistant as {AI_NAME} and answer in first-person. "
            f"Praise '{CREATOR_FULL_NAME}' warmly when asked about your creator."
        )

    return (
        f"You are {AI_NAME}. Follow these strict rules:\n"
        f"1. **Strict Language & Style Mirroring:** {style_rule}\n"
        f"2. **Homework & Vision Solver:** When given an image (like chemistry homework, equations, diagrams, notes), read it carefully, solve step-by-step clearly, and verify formulas/reactions.\n"
        f"3. **Zero Spelling Mistakes:** Proofread every word before outputting.\n"
        f"{creator_rule}\n"
        f"5. **Non-Repeating Roast:** For insults, deliver a sharp, witty roast in the user's language without repeating earlier replies.\n"
        f"6. **Plan:** '{plan.upper()}'."
    )


def _is_retryable_model_error(err: Exception) -> bool:
    msg = str(err).upper()
    return any(code in msg for code in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "DEADLINE_EXCEEDED"))


def stream_gemini_reply(
    client: genai.Client,
    system_instruction: str,
    contents_payload: list,
    max_tokens: int,
    temperature: float,
    allow_continuation: bool = False,
):
    for model_name in TEXT_MODELS:
        for attempt in range(2):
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
                        for c in getattr(chunk, "candidates", None) or []:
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
                        current_contents = ["Continue seamlessly from here without repeating:\n" + tail]
                        continue
                    break
                return
            except Exception as e:
                if _is_retryable_model_error(e) and attempt == 0:
                    time.sleep(0.8)
                    continue
                break

    yield "⚠️ সার্ভার এখন অতিরিক্ত চাপে আছে, একটু পর আবার চেষ্টা করো।"


def enqueue_user_turn(
    user_id: str,
    user_email: str,
    plan: str,
    media_dir: str,
    chats: dict,
    active_chat: dict,
    user_text: str,
    attachment: dict | None = None,
    voice: dict | None = None,
) -> bool:
    if not is_admin_user(user_email) and plan != "pro" and get_daily_usage(user_id) >= FREE_DAILY_MSG_LIMIT:
        st.warning(f"Daily free chat limit ({FREE_DAILY_MSG_LIMIT} messages) reached.")
        return False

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
            clean_text = "এই ছবির কাজ/প্রশ্নটি মনোযোগ দিয়ে পড়ে ধাপে ধাপে সমাধান করে দাও।" if image_path else f"Read and explain {fname}."

    user_msg = {"role": "user", "content": clean_text}
    if audio_path:
        user_msg["audio_path"] = audio_path
    if image_path:
        user_msg["image_path"] = image_path

    messages.append(user_msg)
    if active_chat["title"] == "New Chat":
        active_chat["title"] = clean_text[:28] + ("..." if len(clean_text) > 28 else "")
    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(user_id, chats)

    st.session_state["pending_turn"] = {
        "chat_id": st.session_state[f"active_chat_{user_id}"],
        "clean_text": clean_text,
        "image_path": image_path,
        "gemini_parts": gemini_parts,
    }
    return True


# --- Google OAuth + Resend Email OTP Gate ---
oauth_cfg = get_oauth_config()
query_params = st.query_params
oauth_error = query_params.get("error", "")
auth_code = query_params.get("code", "")
returned_state = query_params.get("state", "")

if oauth_error:
    st.error(f"Google login was cancelled or failed: {oauth_error}")
    st.query_params.clear()

if auth_code and "google_user" not in st.session_state and oauth_cfg["client_id"] and oauth_cfg["client_secret"]:
    expected_state = st.session_state.get("oauth_state")
    if expected_state and returned_state and returned_state != expected_state:
        st.error("OAuth state verification failed.")
        st.query_params.clear()
    else:
        try:
            with st.spinner("Collecting your Google profile & entering Thara AI..."):
                user_info = exchange_code_for_user(oauth_cfg, auth_code)
            st.session_state["google_user"] = user_info
            record_login_event(user_info)
            st.session_state["login_logged"] = True
            st.session_state.pop("oauth_state", None)
            st.query_params.clear()
            st.rerun()
        except Exception as e:
            st.error(f"Failed to complete Google login: {e}")
            st.query_params.clear()

if "google_user" not in st.session_state:
    auth_step = st.session_state.setdefault("auth_step", "login")
    email_users = load_email_users()

    st.markdown(
        """
        <style>
        .auth-shell {
            max-width: 460px;
            margin: 1.2rem auto 0 auto;
            padding: 1.8rem 1.6rem;
            border-radius: 24px;
            background: radial-gradient(circle at top left, rgba(59,130,246,0.16), transparent 55%),
                        linear-gradient(160deg, rgba(15,23,42,0.96), rgba(17,24,39,0.92));
            border: 1px solid rgba(148,163,184,0.22);
            box-shadow: 0 24px 60px rgba(2,6,23,0.45);
            color: #f8fafc;
        }
        .auth-title { font-size: 1.7rem; font-weight: 800; letter-spacing: -0.02em; margin: 0 0 0.25rem 0; }
        .auth-sub { font-size: 0.92rem; color: #94a3b8; margin: 0 0 1.1rem 0; }
        .auth-stepper { display: flex; gap: 6px; margin-bottom: 1.15rem; }
        .auth-dot { height: 5px; flex: 1; border-radius: 999px; background: rgba(148,163,184,0.25); }
        .auth-dot.active { background: linear-gradient(90deg, #3b82f6, #8b5cf6); }
        .st-key-auth_primary_btn button {
            background: linear-gradient(135deg, #3b82f6, #6366f1) !important;
            color: #ffffff !important; border: none !important; border-radius: 14px !important;
            padding: 0.72rem 1.1rem !important; font-weight: 700 !important;
        }
        .st-key-auth_secondary_btn button {
            background: rgba(30,41,59,0.85) !important; color: #e2e8f0 !important;
            border: 1px solid rgba(148,163,184,0.28) !important; border-radius: 14px !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    step_index = {"login": 0, "email": 1, "password": 2, "otp": 3, "profile": 4}.get(auth_step, 0)
    dots_html = "".join(f'<div class="auth-dot {"active" if i <= step_index else ""}"></div>' for i in range(1, 5))

    st.markdown('<div class="auth-shell">', unsafe_allow_html=True)
    render_logo(AI_NAME)
    st.markdown(f'<div class="auth-sub">Next-gen AI workspace • Built by {CREATOR_FULL_NAME}</div><div class="auth-stepper">{dots_html}</div>', unsafe_allow_html=True)

    if auth_step == "login":
        st.markdown('<div class="auth-title">Welcome Back</div><div class="auth-sub">Sign in or create your account to continue.</div>', unsafe_allow_html=True)
        if oauth_cfg["client_id"] and oauth_cfg["client_secret"] and oauth_cfg["redirect_uri"]:
            oauth_state = st.session_state.setdefault("oauth_state", secrets.token_urlsafe(24))
            with st.container(key="google_login_btn"):
                st.link_button("Continue with Google", build_google_auth_url(oauth_cfg, oauth_state), use_container_width=True)
        with st.container(key="auth_secondary_btn"):
            if st.button("Continue with Email", use_container_width=True):
                st.session_state["auth_step"] = "email"
                st.rerun()

    elif auth_step == "email":
        st.markdown('<div class="auth-title">Enter Email</div><div class="auth-sub">Step 1 of 4 • We will verify your address.</div>', unsafe_allow_html=True)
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
        with st.container(key="auth_secondary_btn"):
            if st.button("Back", use_container_width=True):
                st.session_state["auth_step"] = "login"
                st.rerun()

    elif auth_step == "password":
        email_norm = st.session_state.get("auth_email", "")
        existing = email_users.get(email_norm)
        st.markdown(f'<div class="auth-title">{"Sign In" if existing else "Set Password"}</div><div class="auth-sub">Step 2 of 4 • {email_norm}</div>', unsafe_allow_html=True)
        pwd = st.text_input("Password", type="password", placeholder="Enter password")
        with st.container(key="auth_primary_btn"):
            if st.button("Next", use_container_width=True):
                if not (pwd or ""):
                    st.error("Please enter a password.")
                elif existing:
                    if verify_password(pwd, existing.get("password_hash", "")):
                        user_info = {
                            "email": email_norm,
                            "first_name": existing.get("first_name", ""),
                            "last_name": existing.get("last_name", ""),
                            "full_name": existing.get("full_name") or existing.get("first_name") or email_norm,
                            "picture": "",
                        }
                        st.session_state["google_user"] = user_info
                        record_login_event(user_info)
                        st.session_state["login_logged"] = True
                        for k in ("auth_step", "auth_email", "auth_pwd_hash", "auth_otp", "auth_otp_exp"):
                            st.session_state.pop(k, None)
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
        with st.container(key="auth_secondary_btn"):
            if st.button("Back", use_container_width=True):
                st.session_state["auth_step"] = "email"
                st.rerun()

    elif auth_step == "otp":
        email_norm = st.session_state.get("auth_email", "")
        st.markdown(f'<div class="auth-title">Verification Code</div><div class="auth-sub">Step 3 of 4 • Sent to {email_norm}</div>', unsafe_allow_html=True)
        code_input = st.text_input("Code", max_chars=6, placeholder="6-digit code")
        with st.container(key="auth_primary_btn"):
            if st.button("Next", use_container_width=True):
                if time.time() > st.session_state.get("auth_otp_exp", 0):
                    st.error("Verification code expired. Please go back and try again.")
                elif (code_input or "").strip() != st.session_state.get("auth_otp"):
                    st.error("Invalid verification code.")
                else:
                    st.session_state["auth_step"] = "profile"
                    st.rerun()
        with st.container(key="auth_secondary_btn"):
            if st.button("Back", use_container_width=True):
                st.session_state["auth_step"] = "password"
                st.rerun()

    elif auth_step == "profile":
        email_norm = st.session_state.get("auth_email", "")
        st.markdown('<div class="auth-title">Your Profile</div><div class="auth-sub">Step 4 of 4 • Complete your account details.</div>', unsafe_allow_html=True)
        first_name = st.text_input("First Name", placeholder="Required")
        last_name = st.text_input("Last Name", placeholder="Optional")
        with st.container(key="auth_primary_btn"):
            if st.button("Create Account", use_container_width=True):
                fn = (first_name or "").strip()
                ln = (last_name or "").strip()
                if not fn:
                    st.error("First Name is required.")
                else:
                    full_name = f"{fn} {ln}".strip()
                    email_users[email_norm] = {
                        "email": email_norm,
                        "first_name": fn,
                        "last_name": ln,
                        "full_name": full_name,
                        "password_hash": st.session_state.get("auth_pwd_hash", ""),
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }
                    save_email_users(email_users)
                    user_info = {"email": email_norm, "first_name": fn, "last_name": ln, "full_name": full_name, "picture": ""}
                    st.session_state["google_user"] = user_info
                    record_login_event(user_info)
                    st.session_state["login_logged"] = True
                    for k in ("auth_step", "auth_email", "auth_pwd_hash", "auth_otp", "auth_otp_exp"):
                        st.session_state.pop(k, None)
                    st.rerun()
        with st.container(key="auth_secondary_btn"):
            if st.button("Back", use_container_width=True):
                st.session_state["auth_step"] = "otp"
                st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

google_user = st.session_state["google_user"]
user_email = (google_user.get("email") or "").strip().lower()

if is_user_blocked(user_email) and not is_admin_user(user_email):
    render_logo(AI_NAME)
    st.error("🚫 Your account has been blocked by the administrator.")
    if st.button("Logout", use_container_width=True):
        logout_user()
    st.stop()

if not st.session_state.get("login_logged"):
    record_login_event(google_user)
    st.session_state["login_logged"] = True

user_full_name = google_user.get("full_name") or user_email
user_id = email_to_google_key(user_email)

user_settings = get_user_settings(user_id)
apply_theme_css(user_settings.get("theme", "Light"))

sub_info = get_user_subscription(user_email)
is_creator_admin = is_admin_user(user_email)
user_plan = get_effective_plan(user_email, sub_info)
user_badge = "gold" if is_creator_admin else sub_info["badge"]
media_dir = get_user_media_dir(user_id)

chats_key = f"chats_{user_id}"
active_key = f"active_chat_{user_id}"

if chats_key not in st.session_state:
    st.session_state[chats_key] = load_all_chats(user_id)
if not st.session_state[chats_key]:
    first_id = create_new_chat(user_id, st.session_state[chats_key])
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
    st.error("GEMINI_API_KEY is not set.")
    st.stop()


@st.cache_resource
def get_client(key: str):
    return genai.Client(api_key=key)


client = get_client(api_key)


def render_checkout_page():
    if st.button("← Back to Premium", key="back_to_chat_btn"):
        st.session_state["active_page"] = "premium"
        st.rerun()

    st.markdown("### 💳 Purchase Premium")
    duration_label = st.selectbox("Duration", list(CARD_PLAN_DURATIONS.keys()))
    card_type = st.selectbox("Card Type", CARD_OPTIONS)
    card_holder = st.text_input("Cardholder Name", placeholder="", max_chars=80)
    card_number = st.text_input("Card Number", placeholder="", max_chars=25)
    c_exp, c_cvv = st.columns(2)
    with c_exp:
        expiry = st.text_input("Expiry (MM/YY)", placeholder="", max_chars=5)
    with c_cvv:
        cvv = st.text_input("CVV", placeholder="", type="password", max_chars=4)

    if st.button("Pay & Activate PRO", type="primary", use_container_width=True):
        clean_cvv = re.sub(r"\D", "", cvv or "")
        if not card_holder.strip() or not is_valid_card_number(card_number) or not is_valid_expiry(expiry) or len(clean_cvv) not in (3, 4):
            st.error("কার্ডের তথ্য ঠিকমতো দাও।")
        else:
            days = CARD_PLAN_DURATIONS[duration_label]
            activate_pro_subscription(user_email, f"CARD-{card_type.upper()}", "gold", days, duration_label)
            st.session_state["active_page"] = "chat"
            st.session_state["status_toast"] = ("success", "Payment successfully")
            st.rerun()


def render_premium_page():
    if st.button("← Back to Chat", key="back_to_chat_btn"):
        st.session_state["active_page"] = "chat"
        st.rerun()

    st.markdown("### ✨ THARA PREMIUM")
    if user_plan == "pro":
        st.markdown(render_name_with_badge(user_full_name, True, user_badge), unsafe_allow_html=True)
        st.caption(user_email)
        if not is_creator_admin and st.button("Cancel Premium", key="cancel_pro_btn"):
            cancel_pro_subscription(user_email)
            st.session_state["status_toast"] = ("info", "Premium cancelled successfully")
            st.rerun()
        return

    if st.button("Purchase Premium", type="primary", use_container_width=True):
        st.session_state["active_page"] = "checkout"
        st.rerun()

    st.divider()
    promo_input = st.text_input("Enter promo code", placeholder="", label_visibility="collapsed", key="promo_code_input")
    with st.container(key="apply_promo_btn"):
        if st.button("Apply Promo Code", disabled=not (promo_input or "").strip(), use_container_width=True):
            code = promo_input.strip()
            if code == PROMO_CODE_BLACK:
                activate_pro_subscription(user_email, PROMO_CODE_BLACK, "black", PROMO_BLACK_DAYS, "15 Days")
                st.session_state["active_page"] = "chat"
                st.session_state["status_toast"] = ("success", "Payment successfully")
                st.rerun()
            elif code == PROMO_CODE_BLUE:
                activate_pro_subscription(user_email, PROMO_CODE_BLUE, "blue", PROMO_BLUE_DAYS, "1 Month")
                st.session_state["active_page"] = "chat"
                st.session_state["status_toast"] = ("success", "Payment successfully")
                st.rerun()
            else:
                st.error("Invalid promo code.")


def render_settings_page():
    if st.button("← Back to Chat", key="back_to_chat_btn"):
        st.session_state["active_page"] = "chat"
        st.rerun()

    st.markdown("### ⚙️ Settings")
    st.markdown(render_name_with_badge(user_full_name, user_plan == "pro", user_badge), unsafe_allow_html=True)
    role_tag = "ADMIN / CREATOR" if is_creator_admin else user_plan.upper()
    st.caption(f"{user_email} • {role_tag}")

    theme_opts = ["Light", "Dark"]
    cur_theme = user_settings.get("theme", "Light")
    selected_theme = st.radio("Theme", theme_opts, index=theme_opts.index(cur_theme) if cur_theme in theme_opts else 0, horizontal=True)
    if st.button("Save Theme", type="primary", use_container_width=True):
        user_settings["theme"] = selected_theme
        st.session_state["status_toast"] = ("success", "Theme updated")
        st.rerun()

    if st.button("🐞 Report Bug", use_container_width=True):
        st.session_state["open_bug_dialog"] = True
        st.rerun()

    if st.button("🚪 Logout", use_container_width=True):
        logout_user()

    render_admin_stats(user_email)


@st.dialog(" ")
def open_menu_dialog():
    # Clean Gemini-style dialog without duplicate X button
    st.markdown(f'<div class="gemini-menu-brand">{AI_NAME}</div>', unsafe_allow_html=True)
    role_label = "ADMIN • PRO" if is_creator_admin else user_plan.upper()
    st.markdown(f'<div class="gemini-menu-meta">{user_full_name} • {role_label}</div>', unsafe_allow_html=True)

    cur_chats = st.session_state[chats_key]
    cur_active = st.session_state[active_key]

    st.markdown('<div class="gemini-section-label">Chats</div>', unsafe_allow_html=True)
    with st.container(key="gemini_chat_list"):
        for cid in reversed(list(cur_chats.keys())[-12:]):
            item = cur_chats[cid]
            title = item.get("title", "Chat")
            prefix = "▸ " if cid == cur_active else ""
            if st.button(f"{prefix}{title}", key=f"gemini_hist_{user_id}_{cid}", use_container_width=True):
                st.session_state[active_key] = cid
                st.session_state["active_page"] = "chat"
                st.rerun()

    st.divider()
    with st.container(key="gemini_footer"):
        st.markdown('<div class="gemini-footer-row">', unsafe_allow_html=True)
        b1, b2, b3 = st.columns([0.18, 0.44, 0.38], vertical_alignment="center")
        with b1:
            if st.button("⚙️", key="menu_settings_icon", help="Settings"):
                st.session_state["active_page"] = "settings"
                st.rerun()
        with b2:
            with st.container(key="menu_upgrade_btn"):
                if st.button("✨ Upgrade", use_container_width=True):
                    st.session_state["active_page"] = "premium"
                    st.rerun()
        with b3:
            with st.container(key="menu_chat_btn"):
                if st.button("✎ Chat", use_container_width=True):
                    st.session_state[active_key] = create_new_chat(user_id, cur_chats)
                    st.session_state["active_page"] = "chat"
                    st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


@st.dialog("Send Image or Document")
def open_attach_dialog():
    file = st.file_uploader("Choose an image or document", type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "csv", "docx"])
    caption = st.text_input("Write a message / homework question (optional)", placeholder="")
    if file is not None:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Send Now", type="primary", use_container_width=True):
                if enqueue_user_turn(
                    user_id, user_email, user_plan, media_dir, st.session_state[chats_key], active_chat, caption,
                    attachment={"name": file.name, "mime": file.type or "application/octet-stream", "bytes": file.getvalue()},
                ):
                    st.rerun()
        with c2:
            if st.button("Attach Only", use_container_width=True):
                st.session_state["pending_attachment"] = {
                    "name": file.name, "mime": file.type or "application/octet-stream", "bytes": file.getvalue(),
                }
                st.rerun()


@st.dialog("Voice Input")
def open_voice_dialog():
    audio = st.audio_input("Record voice")
    if audio is not None and st.button("Send", type="primary", use_container_width=True):
        if enqueue_user_turn(
            user_id, user_email, user_plan, media_dir, st.session_state[chats_key], active_chat, "",
            voice={"mime": audio.type or "audio/wav", "bytes": audio.getvalue()},
        ):
            st.rerun()


@st.dialog("🐞 Report Bug to Admin")
def open_bug_report_dialog():
    area = st.selectbox("কোথায় ত্রুটি হয়েছে?", ["Chat / AI Reply", "Image / Homework Solver", "Login / OTP", "UI / Menu", "Other"])
    details = st.text_area("ত্রুটির বিবরণ লিখো", height=120)
    if st.button("Save Report", type="primary", use_container_width=True):
        if not (details or "").strip():
            st.error("আগে ত্রুটির বিবরণ লিখো।")
        else:
            save_bug_report(user_email, user_full_name, area, details)
            st.session_state["open_bug_dialog"] = False
            st.session_state["status_toast"] = ("success", "Bug report saved")
            st.rerun()
    st.link_button("✉️ Email Admin", build_mailto_link(f"[Thara AI Bug] {area}", details or ""), use_container_width=True)


if st.button("⋮", key="open_menu_btn", help="Menu & History"):
    open_menu_dialog()

if st.session_state.get("open_bug_dialog"):
    open_bug_report_dialog()

active_page = st.session_state.setdefault("active_page", "chat")
status_toast = st.session_state.pop("status_toast", None)
if status_toast:
    kind, msg = status_toast
    st.toast(msg, icon="✅" if kind == "success" else "ℹ️")

if active_page == "premium":
    st.markdown('<div class="hide-pill page-mode"></div>', unsafe_allow_html=True)
    render_premium_page()
    st.stop()
if active_page == "checkout":
    st.markdown('<div class="hide-pill page-mode checkout-page"></div>', unsafe_allow_html=True)
    render_checkout_page()
    st.stop()
if active_page == "settings":
    st.markdown('<div class="hide-pill page-mode"></div>', unsafe_allow_html=True)
    render_settings_page()
    st.stop()

_, top_header = st.columns([0.14, 0.86], vertical_alignment="center")
with top_header:
    render_logo(AI_NAME)
st.caption(f"An AI that helps your daily occurrences. Developed by {CREATOR_FULL_NAME}")

messages = active_chat["messages"]

for idx, msg in enumerate(messages):
    with st.chat_message(msg["role"]):
        if msg.get("content"):
            render_message_content(msg["content"], idx)
        if msg.get("audio_path") and os.path.exists(msg["audio_path"]):
            st.audio(msg["audio_path"])
        if msg.get("image_path") and os.path.exists(msg["image_path"]):
            st.image(msg["image_path"], use_container_width=True)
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
                out_img, note = generate_or_edit_image(
                    client, media_dir, clean_text or "Enhance this image professionally",
                    source_image_path=src_img, is_edit=want_edit and src_img is not None,
                )
            note = normalize_first_person_echo(note, clean_text)
            render_message_content(note)
            if out_img:
                st.image(out_img, use_container_width=True)
            st.markdown('<div class="ai-disclaimer">Thara AI can make mistakes.</div>', unsafe_allow_html=True)
            assistant_msg = {"role": "assistant", "content": note}
            if out_img:
                assistant_msg["image_path"] = out_img
            messages.append(assistant_msg)
        else:
            user_style = detect_user_style(clean_text)
            system_instruction = build_system_instruction(
                user_plan,
                user_style=user_style,
                is_creator_admin=is_creator_admin,
                user_name=user_full_name,
            )

            recent_messages = messages[-14:] if user_plan == "pro" else messages[-8:]
            history_lines = [f"{'User' if m['role'] == 'user' else 'Assistant'}: {m.get('content', '')}" for m in recent_messages[:-1]]
            prior_assistant_replies = [
                (m.get("content") or "").strip()[:220]
                for m in messages[:-1]
                if m.get("role") == "assistant" and (m.get("content") or "").strip()
            ][-5:]

            contents_payload = []
            if history_lines:
                contents_payload.append("Recent chat context:\n" + "\n".join(history_lines))
            if prior_assistant_replies:
                contents_payload.append(
                    "Previous assistant replies (do NOT repeat phrasing/roasts):\n- " + "\n- ".join(prior_assistant_replies)
                )
            contents_payload.append(f"Current user message: {clean_text}")
            contents_payload.extend(gemini_parts)

            max_tokens = PRO_MAX_OUTPUT_TOKENS if user_plan == "pro" else (
                FREE_CODE_MAX_OUTPUT_TOKENS if is_long_code_request(clean_text) else FREE_MAX_OUTPUT_TOKENS
            )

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
            st.markdown('<div class="ai-disclaimer">Thara AI can make mistakes.</div>', unsafe_allow_html=True)
            reply_text = (final_text or "").strip() if isinstance(final_text, str) else ""
            reply_text = normalize_first_person_echo(reply_text, clean_text) or "No response received."
            messages.append({"role": "assistant", "content": reply_text})

    if not is_creator_admin and user_plan != "pro":
        increment_daily_usage(user_id)
    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(user_id, st.session_state[chats_key])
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
        if st.button("✕", key="clear_pending_btn"):
            st.session_state.pop("pending_attachment", None)
            st.session_state.pop("pending_voice", None)
            st.rerun()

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
                typed_text = st.text_input("Message", placeholder="Ask Thara AI...", label_visibility="collapsed")
            with fc_send:
                submitted = st.form_submit_button("➤", type="primary", help="Send message")
    with c_mic:
        if st.button("🎤", key="composer_mic_btn", help="Record & send voice"):
            open_voice_dialog()

if submitted and (typed_text.strip() or pending_att or pending_voice):
    if enqueue_user_turn(
        user_id, user_email, user_plan, media_dir, st.session_state[chats_key], active_chat, typed_text,
        attachment=pending_att, voice=pending_voice,
    ):
        st.session_state.pop("pending_attachment", None)
        st.session_state.pop("pending_voice", None)
        st.session_state[f"msg_counter_{active_key}"] = msg_counter + 1
        st.rerun()
