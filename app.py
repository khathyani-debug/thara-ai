import os
import streamlit as st
from google import genai
from google.genai import types
from header import render_logo

AI_NAME = "Thara AI"

st.set_page_config(page_title=AI_NAME, page_icon="🤖")
render_logo(AI_NAME)
st.caption("An AI that helps your daily occurrences. Developed by NTX 🤍")

# Chat bubble alignment: User right, AI left
st.markdown(
    """
    <style>
    /* User message -> right side */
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

    /* Assistant message -> left side */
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

    /* Keep code blocks & lists readable inside bubbles */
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

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("কিছু জিজ্ঞেস করো...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    recent_messages = st.session_state.messages[-8:]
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

    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.markdown(reply)
