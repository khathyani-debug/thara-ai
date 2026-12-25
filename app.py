import os
import streamlit as st
from google import genai
from google.genai import types

AI_NAME = "Thara AI"
from header import render_logo

st.set_page_config(page_title=AI_NAME, page_icon="🤖")
render_logo(AI_NAME)

st.caption("An AI that help your daily occurrence.                   Developed by NTX🤍                   ।")

api_key = os.getenv("GEMINI_API_KEY", "").strip()
if not api_key:
    try:
        api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        api_key = ""

if not api_key:
    st.error("GEMINI_API_KEY সেট করা নেই। Secrets-এ যোগ করো।")
    st.stop()

client = genai.Client(api_key=api_key)

system_instruction = (
    f"তোমার নাম {AI_NAME}। কেউ তোমার নাম জিজ্ঞেস করলে বলবে তোমার নাম {AI_NAME}। "
    "সহজ, বন্ধুসুলভ ও স্পষ্ট বাংলায় উত্তর দাও।"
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

    recent_messages = st.session_state.messages[-12:]
    history_text = "\n".join(
        f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}"
        for m in recent_messages
    )

    models_to_try = [
        "gemini-3.8-flash",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
    ]

    reply = None
    last_error = None
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=history_text,
                config=types.GenerateContentConfig(system_instruction=system_instruction),
            )
            reply = response.text or "কোনো উত্তর আসেনি।"
            break
        except Exception as e:
            last_error = e

    if reply is None:
        reply = f"উত্তর আনতে সমস্যা হচ্ছে: {last_error}"

    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.markdown(reply)
