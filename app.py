"""
app.py
MediSense AI — Main Entry Point Router & Application Launcher
"""

import streamlit as st
from components.styles import inject_styles

st.set_page_config(
    page_title="MediSense AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

inject_styles()

# Session state init
if 'models' not in st.session_state:
    st.session_state.models = {}
if 'explainers' not in st.session_state:
    st.session_state.explainers = {}
if 'last_prediction' not in st.session_state:
    st.session_state.last_prediction = None

# Sidebar branding
with st.sidebar:
    st.markdown("""
    <div style="text-align: center; padding: 12px 0;">
        <span style="font-size: 38px;">🧠</span>
        <h3 style="margin: 4px 0 0 0; color: #F1F5F9; font-weight: 700; letter-spacing: -0.5px;">MediSense AI</h3>
        <div style="font-size: 11px; color: #94A3B8; letter-spacing: 1.5px; text-transform: uppercase;">CLINICAL DECISION SUPPORT</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div style="font-size: 12px; color: #94A3B8;">
        <div style="margin-bottom: 8px;"><span class="badge-critical">CRITICAL</span> &nbsp;≥ 80% risk</div>
        <div style="margin-bottom: 8px;"><span class="badge-high">HIGH</span> &nbsp;55–79% risk</div>
        <div style="margin-bottom: 8px;"><span class="badge-moderate">MODERATE</span> &nbsp;30–54% risk</div>
        <div><span class="badge-low">LOW</span> &nbsp;&lt; 30% risk</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")
    st.caption("🏥 Real hospital patient data")
    st.caption("⚖️ Ethics cleared · Fully de-identified")

# Home page content
st.markdown("""
<div style="text-align: center; margin-bottom: 32px; padding-top: 12px;">
    <h1 style="font-size: 46px; font-weight: 800; color: #F1F5F9; margin-bottom: 8px; letter-spacing: -1px;">🧠 MediSense AI</h1>
    <p style="font-size: 16px; color: #94A3B8; max-width: 680px; margin: 0 auto; line-height: 1.6;">
        Multi-disease clinical prediction system. Get instant risk scores for <strong>Diabetes</strong>, 
        <strong>Heart Disease</strong>, and <strong>Liver Disease</strong> — with plain-English explanations your clinical team can act on immediately.
    </p>
</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("""
    <div class="metric-card" style="border-top: 4px solid #EF4444;">
        <div style="font-size: 32px; margin-bottom: 4px;">🩸</div>
        <div class="metric-number" style="color: #EF4444;">93.7%</div>
        <div class="metric-label">Diabetes AUC-ROC</div>
    </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown("""
    <div class="metric-card" style="border-top: 4px solid #F43F5E;">
        <div style="font-size: 32px; margin-bottom: 4px;">❤️</div>
        <div class="metric-number" style="color: #F43F5E;">84.3%</div>
        <div class="metric-label">Heart Disease AUC-ROC</div>
    </div>
    """, unsafe_allow_html=True)
with col3:
    st.markdown("""
    <div class="metric-card" style="border-top: 4px solid #F59E0B;">
        <div style="font-size: 32px; margin-bottom: 4px;">🫀</div>
        <div class="metric-number" style="color: #F59E0B;">86.4%</div>
        <div class="metric-label">Liver Disease AUC-ROC</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.info("🏥 Real hospital data")
with c2:
    st.info("⚡ Under 2 min analysis")
with c3:
    st.info("🔍 SHAP explanations")
with c4:
    st.info("📊 18 models benchmarked")
