"""
streamlit_app.py
MediSense AI — Phase 4: Streamlit Multi-Page Application
Home Page: Project overview, disease selectors, team & ethics info.
"""

import streamlit as st
import os, sys, json
import joblib
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# ── Page Configuration ──────────────────────────────────────────────────────────
st.set_page_config(
    page_title="MediSense AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Cached Resource Loading ─────────────────────────────────────────────────────
MODELS_DIR  = os.path.join(BASE_DIR, "models")
PREPROC_DIR = os.path.join(BASE_DIR, "preprocessing")
SPLITS_DIR  = os.path.join(BASE_DIR, "data", "splits")

@st.cache_resource
def load_model(disease):
    """Load the best (Random Forest) model for a disease."""
    path = os.path.join(MODELS_DIR, disease, "Random_Forest.pkl")
    return joblib.load(path)

@st.cache_resource
def load_scaler(disease):
    """Load the fitted StandardScaler for a disease."""
    path = os.path.join(PREPROC_DIR, "scalers", f"{disease}_scaler.pkl")
    return joblib.load(path)

@st.cache_resource
def load_pipeline(disease):
    """Load the full pipeline dict for a disease."""
    path = os.path.join(PREPROC_DIR, f"{disease}_pipeline.pkl")
    return joblib.load(path)

@st.cache_resource
def load_encoder(disease):
    """Load label encoder (liver Gender)."""
    path = os.path.join(PREPROC_DIR, "encoders", f"{disease}_encoder.pkl")
    if os.path.exists(path):
        return joblib.load(path)
    return None

@st.cache_resource
def load_train_data(disease):
    """Load X_train for SHAP background."""
    path = os.path.join(SPLITS_DIR, f"{disease}_X_train.csv")
    return pd.read_csv(path)

# Pre-load all models into session state
if "models_loaded" not in st.session_state:
    st.session_state.models_loaded = True
    for d in ["diabetes", "heart", "liver"]:
        st.session_state[f"model_{d}"] = load_model(d)
        st.session_state[f"scaler_{d}"] = load_scaler(d)
        st.session_state[f"pipeline_{d}"] = load_pipeline(d)
        st.session_state[f"train_{d}"] = load_train_data(d)

# ── Custom CSS ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

* { font-family: 'Inter', sans-serif; }

.main-title {
    text-align: center;
    font-size: 3.5rem;
    font-weight: 900;
    background: linear-gradient(135deg, #00d4ff, #0099ff, #7c3aed);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0.2rem;
    letter-spacing: -1px;
}

.sub-title {
    text-align: center;
    font-size: 1.15rem;
    color: #8b92a8;
    margin-bottom: 2.5rem;
    font-weight: 400;
}

.disease-card {
    background: linear-gradient(145deg, #0d1117 0%, #161b22 100%);
    border: 1px solid rgba(0,212,255,0.15);
    border-radius: 16px;
    padding: 2rem 1.5rem;
    text-align: center;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    position: relative;
    overflow: hidden;
    min-height: 260px;
}

.disease-card:hover {
    border-color: rgba(0,212,255,0.5);
    transform: translateY(-4px);
    box-shadow: 0 12px 40px rgba(0,212,255,0.12);
}

.disease-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    border-radius: 16px 16px 0 0;
}

.card-diabetes::before { background: linear-gradient(90deg, #e84393, #fd79a8); }
.card-heart::before    { background: linear-gradient(90deg, #ff4757, #ff6b81); }
.card-liver::before    { background: linear-gradient(90deg, #ffa502, #ffbe76); }

.card-icon { font-size: 3rem; margin-bottom: 0.5rem; display: block; }

.card-title {
    font-size: 1.3rem;
    font-weight: 700;
    color: #e4e8f4;
    margin-bottom: 0.4rem;
}

.card-desc {
    font-size: 0.85rem;
    color: #6b7280;
    margin-bottom: 1rem;
    line-height: 1.5;
}

.card-stat {
    display: inline-block;
    background: rgba(0,212,255,0.08);
    border: 1px solid rgba(0,212,255,0.15);
    border-radius: 8px;
    padding: 0.35rem 0.7rem;
    font-size: 0.78rem;
    color: #00d4ff;
    font-weight: 600;
    margin: 0.15rem;
}

.badge-hospital {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    background: linear-gradient(135deg, rgba(16,185,129,0.1), rgba(16,185,129,0.05));
    border: 1px solid rgba(16,185,129,0.3);
    color: #10b981;
    padding: 0.6rem 1.2rem;
    border-radius: 50px;
    font-size: 0.85rem;
    font-weight: 600;
    margin: 0.5rem auto;
}

.ethics-box {
    background: linear-gradient(145deg, rgba(124,58,237,0.06), rgba(124,58,237,0.02));
    border: 1px solid rgba(124,58,237,0.2);
    border-radius: 12px;
    padding: 1.5rem;
    margin-top: 1rem;
}

.ethics-title {
    font-size: 1rem;
    font-weight: 700;
    color: #a78bfa;
    margin-bottom: 0.5rem;
}

.ethics-text {
    font-size: 0.82rem;
    color: #8b92a8;
    line-height: 1.7;
}

.gap-box {
    background: linear-gradient(145deg, rgba(0,212,255,0.06), rgba(0,153,255,0.03));
    border: 1px solid rgba(0,212,255,0.15);
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    margin-bottom: 0.8rem;
}

.gap-label {
    font-size: 0.7rem;
    font-weight: 700;
    color: #00d4ff;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    margin-bottom: 0.3rem;
}

.gap-text {
    font-size: 0.88rem;
    color: #d4d8e8;
    line-height: 1.6;
}

.team-section {
    text-align: center;
    margin-top: 1.5rem;
    padding: 1.5rem;
    background: linear-gradient(145deg, #0d1117 0%, #161b22 100%);
    border: 1px solid rgba(0,212,255,0.08);
    border-radius: 12px;
}

.section-header {
    font-size: 1.5rem;
    font-weight: 800;
    color: #e4e8f4;
    margin-bottom: 1rem;
    letter-spacing: -0.5px;
}

.sidebar-badge {
    text-align: center;
    padding: 1rem;
    background: linear-gradient(145deg, rgba(0,212,255,0.08), rgba(124,58,237,0.08));
    border-radius: 12px;
    border: 1px solid rgba(0,212,255,0.12);
    margin-bottom: 1rem;
}

.sidebar-badge-text {
    font-size: 0.75rem;
    color: #8b92a8;
    margin-top: 0.5rem;
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar ─────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="sidebar-badge">
        <span style="font-size:2.2rem;">🧠</span>
        <h3 style="margin:0.3rem 0 0;color:#00d4ff;font-size:1.1rem;">MediSense AI</h3>
        <div class="sidebar-badge-text">Multi-Disease Prediction<br>with Explainable AI</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 📋 Navigation")
    st.markdown("""
    Use the sidebar pages to navigate:
    - 🩸 **Diabetes Predictor**
    - ❤️ **Heart Disease Predictor**
    - 🫀 **Liver Disease Predictor**
    - 📊 **Model Comparison**
    - 🔬 **EDA Explorer**
    """)
    st.markdown("---")
    st.markdown("""
    <div class="badge-hospital">🏥 Real Hospital Data</div>
    """, unsafe_allow_html=True)
    st.caption("Built with Streamlit • SHAP • scikit-learn • XGBoost")

# ── Main Content ────────────────────────────────────────────────────────────────
st.markdown('<h1 class="main-title">🧠 MediSense AI</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Explainable Multi-Disease Prediction System · Powered by Real Hospital Data & SHAP</p>', unsafe_allow_html=True)

# ── Hospital Data Badge ─────────────────────────────────────────────────────────
col_badge = st.columns([1, 2, 1])
with col_badge[1]:
    st.markdown("""
    <div style="text-align:center;">
        <span class="badge-hospital">🏥 Trained on Real Hospital Patient Records — Not Benchmark Data</span>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Load Benchmark Stats ────────────────────────────────────────────────────────
bench_path = os.path.join(BASE_DIR, "benchmark_results.csv")
bench = pd.read_csv(bench_path) if os.path.exists(bench_path) else pd.DataFrame()

disease_info = {
    "diabetes": {
        "icon": "🩸", "title": "Diabetes Predictor",
        "desc": "Predicts likelihood of Type 2 Diabetes using 8 clinical features including glucose, BMI, and insulin levels.",
        "color": "#e84393", "card_class": "card-diabetes",
        "page": "1_🩸_Diabetes_Predictor",
    },
    "heart": {
        "icon": "❤️", "title": "Heart Disease Predictor",
        "desc": "Predicts cardiovascular disease risk using 13 clinical features including ECG, cholesterol, and exercise response.",
        "color": "#ff4757", "card_class": "card-heart",
        "page": "2_❤️_Heart_Disease_Predictor",
    },
    "liver": {
        "icon": "🫀", "title": "Liver Disease Predictor",
        "desc": "Predicts liver disease using 10 clinical features including bilirubin, ALT, AST, and albumin levels.",
        "color": "#ffa502", "card_class": "card-liver",
        "page": "3_🫀_Liver_Disease_Predictor",
    },
}

# ── Disease Selector Cards ──────────────────────────────────────────────────────
st.markdown('<h2 class="section-header">🎯 Select a Disease Predictor</h2>', unsafe_allow_html=True)

cols = st.columns(3, gap="large")
for i, (disease, info) in enumerate(disease_info.items()):
    with cols[i]:
        sub = bench[bench["Disease"] == disease] if not bench.empty else pd.DataFrame()
        if not sub.empty:
            best = sub[sub["is_best"] == True]
            best_row = best.iloc[0] if not best.empty else sub.iloc[0]
            auc = f"{best_row['AUC_ROC']:.3f}"
            f1 = f"{best_row['F1']:.3f}"
            algo = best_row['Algorithm']
        else:
            auc, f1, algo = "—", "—", "N/A"

        st.markdown(f"""
        <div class="disease-card {info['card_class']}">
            <span class="card-icon">{info['icon']}</span>
            <div class="card-title">{info['title']}</div>
            <div class="card-desc">{info['desc']}</div>
            <div>
                <span class="card-stat">AUC-ROC: {auc}</span>
                <span class="card-stat">F1: {f1}</span>
            </div>
            <div style="margin-top:0.5rem;">
                <span class="card-stat" style="color:#a78bfa;border-color:rgba(124,58,237,0.2);">Best: {algo}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.page_link(f"pages/{info['page']}.py", label=f"Open {info['title']} →", icon=info['icon'])

# ── Research Gaps Section ───────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<h2 class="section-header">🔬 Research Gaps Addressed</h2>', unsafe_allow_html=True)

gap_cols = st.columns(3, gap="medium")
gaps = [
    ("GAP 1 — NO DEPLOYMENT", "First deployed, publicly accessible multi-disease ML prediction app — not a Jupyter notebook. Clinicians can test predictions in real-time."),
    ("GAP 2 — REAL DATA", "EDA explorer shows real hospital patient distributions — not recycled 30-year-old UCI/Kaggle benchmark data. Novel dataset contribution."),
    ("GAP 3 — CLINICAL UX", "Input fields use clinical units (mg/dL, mmHg, IU/L) with normal range context — making the tool usable by actual clinicians."),
]

for col, (label, text) in zip(gap_cols, gaps):
    with col:
        st.markdown(f"""
        <div class="gap-box">
            <div class="gap-label">{label}</div>
            <div class="gap-text">{text}</div>
        </div>
        """, unsafe_allow_html=True)

# ── Ethics & Team Section ───────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
ecol1, ecol2 = st.columns(2, gap="large")

with ecol1:
    st.markdown("""
    <div class="ethics-box">
        <div class="ethics-title">⚖️ Ethics & Data Provenance</div>
        <div class="ethics-text">
            • Data collected under institutional ethics approval<br>
            • All records fully de-identified — no personal identifiers retained<br>
            • Source: Real hospital patient records, manually collected & anonymised<br>
            • Identifiers removed: Name, Patient ID, Phone, Aadhaar, Address<br>
            • Purpose: Multi-disease ML prediction research (novel dataset contribution)
        </div>
    </div>
    """, unsafe_allow_html=True)

with ecol2:
    st.markdown("""
    <div class="team-section">
        <div style="font-size:1.8rem;margin-bottom:0.5rem;">👨‍🔬</div>
        <div class="ethics-title" style="color:#00d4ff;">Project Information</div>
        <div class="ethics-text" style="text-align:left;">
            • <strong>Project:</strong> MediSense AI — Explainable Multi-Disease Prediction<br>
            • <strong>Phase:</strong> 4 of 5 — Streamlit Web Application<br>
            • <strong>Stack:</strong> Python · scikit-learn · XGBoost · SHAP · Streamlit · Plotly<br>
            • <strong>Models:</strong> 18 trained models (6 algorithms × 3 diseases)<br>
            • <strong>Best Models:</strong> Random Forest selected per disease via AUC-ROC
        </div>
    </div>
    """, unsafe_allow_html=True)

# ── Footer ──────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("""
<div style="text-align:center; color:#4b5563; font-size:0.78rem; padding:1rem 0;">
    MediSense AI v4.0 · Phase 4: Streamlit Web Application · 
    Powered by Real Hospital Data & Explainable AI (SHAP)
</div>
""", unsafe_allow_html=True)
