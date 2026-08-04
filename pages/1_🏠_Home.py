"""
1_🏠_Home.py
MediSense AI — Home Overview & Disease Selector Page
"""

import streamlit as st
from components.styles import inject_styles
from components.disease_card import render_disease_card

st.set_page_config(page_title="Home — MediSense AI", page_icon="🏠", layout="wide")
inject_styles()

st.markdown("""
<div style="text-align: center; margin-bottom: 28px;">
    <h1 style="font-size: 38px; font-weight: 800; color: #F1F5F9; margin-bottom: 6px;">🏠 Clinical Overview & Disease Selectors</h1>
    <p style="font-size: 15px; color: #94A3B8;">Select a specialized disease predictor or run multi-disease screening for comprehensive patient evaluation.</p>
</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3, gap="medium")

with col1:
    render_disease_card(
        disease_key="diabetes",
        title="Diabetes Predictor",
        icon="🩸",
        description="Type 2 Diabetes mellitus risk prediction based on 8 key metabolic and clinical parameters.",
        auc_score=93.7,
        border_color="#EF4444"
    )
    if st.button("Open Diabetes Predictor →", key="btn_diabetes", use_container_width=True):
        st.switch_page("pages/2_🩸_Diabetes.py")

with col2:
    render_disease_card(
        disease_key="heart",
        title="Heart Disease Predictor",
        icon="❤️",
        description="Cardiovascular disease risk assessment incorporating ECG readings, lipid panels, and exercise stress test results.",
        auc_score=84.3,
        border_color="#F43F5E"
    )
    if st.button("Open Heart Predictor →", key="btn_heart", use_container_width=True):
        st.switch_page("pages/3_❤️_Heart_Disease.py")

with col3:
    render_disease_card(
        disease_key="liver",
        title="Liver Disease Predictor",
        icon="🫀",
        description="Hepatic dysfunction risk estimation utilizing liver function tests (bilirubin, ALT, AST, protein levels).",
        auc_score=86.4,
        border_color="#F59E0B"
    )
    if st.button("Open Liver Predictor →", key="btn_liver", use_container_width=True):
        st.switch_page("pages/4_🫀_Liver_Disease.py")

st.markdown("<br><br>", unsafe_allow_html=True)
st.markdown('<div class="section-header">⚡ Multi-Disease Screening & System Analytics</div>', unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
with c1:
    if st.button("📊 Run All-Disease Parallel Screening", use_container_width=True):
        st.switch_page("pages/5_📊_All_Diseases.py")
with c2:
    if st.button("📈 View Model Benchmarks & MLOps", use_container_width=True):
        st.switch_page("pages/6_📈_Model_Performance.py")
with c3:
    if st.button("🔬 Explore Hospital Dataset EDA", use_container_width=True):
        st.switch_page("pages/7_🔬_EDA_Explorer.py")
