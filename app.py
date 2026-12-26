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
MEDIA_DIR = "chat_media"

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

    .block-container {
        padding-top: 3.6rem !important;
        padding-bottom: 6.8rem !important;
    }

    /* Fixed three-dot menu button at top-left while scrolling */
    .st-key-open_menu_btn {
        position: fixed !important;
        top: 0.75rem !important;
        left: 0.85rem !important;
        z-index: 999990 !important;
        width: auto !important;
    }
    .st-key-open_menu_btn button {
        border-radius: 999px !important;
        min-width: 2.5rem !important;
        height: 2.5rem !important;
        padding: 0 0.75rem !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.22) !important;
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
        background: linear-gradient(135deg, #1f4e78, #27659c);
        color: #ffffff;
        border-radius: 18px 18px 4px 18px;
        padding: 10px 14px;
        max-width: 85%;
        margin-left: auto;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.14);
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
        flex-direction: row;
        text-align: left;
        gap: 0 !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] {
        background-color: rgba(128, 128, 128, 0.16);
        border-radius: 18px 18px 18px 4px;
        padding: 10px 14px;
        max-width: 85%;
        margin-right: auto;
        border: 1px solid rgba(128, 128, 128, 0.18);
    }
    [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessageContent"] pre,
    [data-testid="stChatMessageContent"] ul,
    [data-testid="stChatMessageContent"] ol {
        margin-bottom: 0.35rem;
        text-align: left;
        word-wrap: break-word;
    }

    /* Gemini-like fixed bottom pill composer */
    .st-key-pill_wrap {
        position: fixed !important;
        bottom: 0.85rem !important;
        left: 50% !important;
        transform: translateX(-50%) !important;
        width: min(760px, calc(100vw - 1.2rem)) !important;
        z-index: 999980 !important;
        background: #f4f6f9 !important;
        border-radius: 999px !important;
        padding: 0.42rem 0.65rem !important;
        box-shadow: 0 6px 24px rgba(15, 23, 42, 0.14) !important;
        border: 1px solid rgba(15, 23, 42, 0.06) !important;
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
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chats, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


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
    st.session_state.pop("pending_attachment", None)
    st.session_state.pop("pending_voice", None)
    st.query_params.clear()
    st.rerun()


def extract_image_prompt(text: str) -> str | None:
    cleaned = (text or "").strip()
    patterns = [
        r"^/image\s+(.+)$",
        r"^/imagine\s+(.+)$",
        r"^(?:generate|create|draw|make)\s+(?:an?\s+)?(?:image|picture|photo|illustration)(?:\s+of)?\s+(.+)$",
        r"^(.+?)\s+(?:এর\s+)?(?:একটি\s+)?(?:ছবি|ইমেজ)\s+(?:তৈরি\s+করো|আঁকো|বানাও|ক্রিয়েট\s+করো)$",
        r"^(?:একটি\s+)?(?:ছবি|ইমেজ)\s+(?:তৈরি\s+করো|আঁকো|বানাও|ক্রিয়েট\s+করো)\s*[:\-]?\s*(.+)$",
    ]
    for pat in patterns:
        m = re.match(pat, cleaned, flags=re.IGNORECASE | re.DOTALL)
        if m:
            return m.group(1).strip()
    return None


def is_long_code_request(text: str) -> bool:
    lowered = (text or "").lower()
    keywords = [
        "code", "python", "javascript", "html", "css", "react", "script",
        "lines", "project", "app", "কোড", "পাইথন", "প্রজেক্ট", "লাইন",
    ]
    return any(k in lowered for k in keywords)


def generate_image_bytes(client: genai.Client, prompt_text: str) -> tuple[bytes | None, str, str]:
    errors = []

    # 1) Try Imagen models first
    for model_name in ["imagen-4.0-generate-001", "imagen-3.0-generate-002"]:
        try:
            res = client.models.generate_images(
                model=model_name,
                prompt=prompt_text,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    output_mime_type="image/png",
                ),
            )
            generated = getattr(res, "generated_images", None) or []
            if generated:
                img_bytes = getattr(generated[0].image, "image_bytes", None)
                if img_bytes:
                    return img_bytes, model_name, ""
            errors.append(f"{model_name}: empty image response")
        except Exception as e:
            errors.append(f"{model_name}: {e}")

    # 2) Fallback to Gemini native image generation
    for model_name in ["gemini-2.5-flash-image", "gemini-3-pro-image-preview"]:
        try:
            res = client.models.generate_content(
                model=model_name,
                contents=f"Generate a clear, high-quality image: {prompt_text}",
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                ),
            )
            candidates = getattr(res, "candidates", None) or []
            for cand in candidates:
                content = getattr(cand, "content", None)
                for part in getattr(content, "parts", None) or []:
                    inline = getattr(part, "inline_data", None)
                    data = getattr(inline, "data", None)
                    if data:
                        return data, model_name, ""
            errors.append(f"{model_name}: no inline image returned")
        except Exception as e:
            errors.append(f"{model_name}: {e}")

    return None, "", "\n".join(errors)


def send_turn(
    client: genai.Client,
    system_instruction: str,
    user_id: str,
    media_dir: str,
    chats: dict,
    active_chat: dict,
    user_text: str,
    attachment: dict | None = None,
    voice: dict | None = None,
) -> None:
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
    save_all_chats(user_id, chats)

    img_prompt = extract_image_prompt(clean_text) if not gemini_parts else None

    if img_prompt:
        with st.spinner("Generating image..."):
            img_bytes, used_img_model, img_err = generate_image_bytes(client, img_prompt)
        if img_bytes:
            gen_path = os.path.join(media_dir, f"gen_{uuid.uuid4().hex[:8]}.png")
            with open(gen_path, "wb") as f:
                f.write(img_bytes)
            reply_text = f"Generated image for: **{img_prompt}** (`{used_img_model}`)"
            messages.append({"role": "assistant", "content": reply_text, "image_path": gen_path})
        else:
            messages.append({"role": "assistant", "content": f"Failed to generate image:\n{img_err}"})
    else:
        recent_messages = messages[-8:]
        history_lines = [
            f"{'User' if m['role'] == 'user' else 'Assistant'}: {m.get('content', '')}"
            for m in recent_messages[:-1]
        ]
        contents_payload = []
        if history_lines:
            contents_payload.append("Recent chat context:\n" + "\n".join(history_lines))
        contents_payload.append(f"Current user message: {clean_text}")
        contents_payload.extend(gemini_parts)

        max_tokens = 8192 if is_long_code_request(clean_text) else 2048
        models_to_try = ["gemini-3.5-flash-lite", "gemini-2.5-flash"]
        reply = None
        errors = []
        for model_name in models_to_try:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents_payload,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        max_output_tokens=max_tokens,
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
            reply = "Failed to get a response:\n" + "\n".join(errors)

        messages.append({"role": "assistant", "content": reply})

    active_chat["updated_at"] = datetime.now().strftime("%d %b %H:%M")
    save_all_chats(user_id, chats)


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
            with st.spinner("Verifying Google account..."):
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
            st.error(f"Failed to complete Google login: {e}")
            st.query_params.clear()

if "google_user" not in st.session_state:
    render_logo(AI_NAME)
    st.caption(f"An AI that helps your daily occurrences. Developed by {CREATOR_NAME} 🤍")
    st.divider()
    st.subheader("Login or Sign up")
    st.write("To keep your data private and safe, please log in with your Google account 😊")
    oauth_state = st.session_state.setdefault("oauth_state", secrets.token_urlsafe(24))
    auth_url = build_google_auth_url(oauth_cfg, oauth_state)
    st.link_button("Continue with Google", auth_url, use_container_width=True)
    st.stop()

google_user = st.session_state["google_user"]
user_email = google_user["email"]
user_id = email_to_google_key(user_email)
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
    st.error("GEMINI_API_KEY is not set. Please add it to Secrets.")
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
    f"4. When asked for code or long projects, write complete, modular, runnable code without placeholders or truncating early; "
    f"if a single project is massive, split it clearly into modules/files and continue on request. "
    f"5. You can read images, documents, and voice messages provided by the user. "
    f"Be friendly, clear, and concise."
)


@st.dialog("Menu & Chat History")
def open_menu_dialog():
    st.caption(f"Signed in as: `{google_user['name']}` ({user_email})")
    st.caption(f"File key: `{user_id}`")

    if st.button("🚪 Logout", use_container_width=True):
        logout_user()

    st.divider()
    cur_chats = st.session_state[chats_key]
    cur_active = st.session_state[active_key]

    if st.button("➕ New Chat", use_container_width=True):
        new_id = create_new_chat(user_id, cur_chats)
        st.session_state[active_key] = new_id
        st.rerun()

    if st.button("🗑️ Delete Current Chat", use_container_width=True):
        del cur_chats[cur_active]
        save_all_chats(user_id, cur_chats)
        if not cur_chats:
            st.session_state[active_key] = create_new_chat(user_id, cur_chats)
        else:
            st.session_state[active_key] = next(iter(cur_chats))
        st.rerun()

    if st.button("🧹 Clear All History for This User", use_container_width=True):
        st.session_state[chats_key] = {}
        save_all_chats(user_id, {})
        st.session_state[active_key] = create_new_chat(user_id, st.session_state[chats_key])
        st.rerun()

    st.divider()
    st.markdown("**Saved Chat History**")
    for cid in reversed(list(cur_chats.keys())):
        item = cur_chats[cid]
        label = f"{item.get('title', 'Chat')} ({item.get('updated_at', '')})"
        is_current = cid == cur_active
        if st.button(
            f"{'✅ ' if is_current else '💬 '}{label}",
            key=f"dialog_chat_{user_id}_{cid}",
            use_container_width=True,
        ):
            st.session_state[active_key] = cid
            st.rerun()


@st.dialog("Send Image or Document")
def open_attach_dialog():
    file = st.file_uploader(
        "Choose an image or document",
        type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "csv", "docx"],
    )
    caption = st.text_input("Write a message / question (optional)", placeholder="Explain this file...")
    if file is not None:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("➤ Send Now", type="primary", use_container_width=True):
                send_turn(
                    client,
                    system_instruction,
                    user_id,
                    media_dir,
                    st.session_state[chats_key],
                    active_chat,
                    caption,
                    attachment={
                        "name": file.name,
                        "mime": file.type or "application/octet-stream",
                        "bytes": file.getvalue(),
                    },
                )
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
    note = st.text_input("Add text note (optional)", placeholder="Reply in Bengali...")
    if audio is not None:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("➤ Send Voice", type="primary", use_container_width=True):
                send_turn(
                    client,
                    system_instruction,
                    user_id,
                    media_dir,
                    st.session_state[chats_key],
                    active_chat,
                    note,
                    voice={
                        "mime": audio.type or "audio/wav",
                        "bytes": audio.getvalue(),
                    },
                )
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

# Top header
_, top_header = st.columns([0.14, 0.86], vertical_alignment="center")
with top_header:
    render_logo(AI_NAME)

st.caption(f"An AI that helps your daily occurrences. Developed by {CREATOR_NAME} 🤍")

messages = active_chat["messages"]

for msg in messages:
    with st.chat_message(msg["role"]):
        if msg.get("content"):
            st.markdown(msg["content"])
        if msg.get("audio_path") and os.path.exists(msg["audio_path"]):
            st.audio(msg["audio_path"])
        if msg.get("image_path") and os.path.exists(msg["image_path"]):
            st.image(msg["image_path"], use_container_width=True)

# Pending chips above pill (only if user chose "Attach Only")
pending_att = st.session_state.get("pending_attachment")
pending_voice = st.session_state.get("pending_voice")
if pending_att or pending_voice:
    chip_cols = st.columns([0.82, 0.18])
    with chip_cols[0]:
        parts_lbl = []
        if pending_att:
            parts_lbl.append(f"📎 {pending_att['name']}")
        if pending_voice:
            parts_lbl.append("🎙️ Voice ready")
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
    send_turn(
        client,
        system_instruction,
        user_id,
        media_dir,
        st.session_state[chats_key],
        active_chat,
        typed_text,
        attachment=pending_att,
        voice=pending_voice,
    )
    st.session_state.pop("pending_attachment", None)
    st.session_state.pop("pending_voice", None)
    st.session_state[f"msg_counter_{active_key}"] = msg_counter + 1
    st.rerun()
