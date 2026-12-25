from pathlib import Path
import streamlit as st

LOGO_FILE = Path(__file__).parent / "logo.png"

def render_logo(title: str = "Thara AI"):
    col1, col2 = st.columns([1, 6])
    with col1:
        if LOGO_FILE.exists():
            st.image(str(LOGO_FILE), width=56)
        else:
            st.write("🤖")
    with col2:
        st.title(title)
