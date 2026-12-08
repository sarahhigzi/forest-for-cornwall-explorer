# This file holds shared text styling for the dashboard. I keep it
# in one place so headings and other text can look consistent
# across pages.

from pathlib import Path
import streamlit as st


def apply_page_typography():
    path = (
        Path(__file__).resolve().parent
        / "assets"
        / "styles"
        / "typography.css"
    )

    st.markdown(
        "<style>"
        + path.read_text(encoding="utf-8")
        + "</style>",
        unsafe_allow_html=True,
    )
