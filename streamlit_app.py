from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Fluxo diário de adesão", layout="wide")
st.iframe(Path(__file__).with_name("fluxo-diario-de-adesao.html"))