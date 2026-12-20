"""Local-only Streamlit entry point. No cloud inference or broker."""
import streamlit as st

from src.dashboard.demo import render_demo
from src.data.demo_cases import local_model_evidence


def analyze_local(tx):
    from src.agents.local_review import review
    with st.status("Running local agents", expanded=True) as status:
        evidence = local_model_evidence(tx)
        result = review(tx, evidence, progress=st.write)
        status.update(label="Local review complete", state="complete", expanded=False)
        return result


st.set_page_config(page_title="AFDIS | Local review", layout="wide")
render_demo(st, analyze_local, local_only=True)
