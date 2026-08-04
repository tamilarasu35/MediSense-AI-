"""
_shared.py
Shared prediction + SHAP display logic for all 3 disease predictor pages.
"""

import streamlit as st
import os, sys, io, gc, base64, warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import shap
import joblib

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

MODELS_DIR  = os.path.join(BASE_DIR, "models")
PREPROC_DIR = os.path.join(BASE_DIR, "preprocessing")
SPLITS_DIR  = os.path.join(BASE_DIR, "data", "splits")

# ── Risk tier definitions ───────────────────────────────────────────────────────
RISK_TIERS = [
    (0.30, "LOW",      "#10b981", "✅"),
    (0.55, "MODERATE", "#f59e0b", "⚠️"),
    (0.80, "HIGH",     "#f97316", "🔶"),
    (1.01, "CRITICAL", "#ef4444", "🔴"),
]

def get_risk_tier(score):
    for thresh, label, color, icon in RISK_TIERS:
        if score < thresh:
            return label, color, icon
    return "CRITICAL", "#ef4444", "🔴"


# ── Clinical units ──────────────────────────────────────────────────────────────
UNITS = {
    "Pregnancies":"", "Glucose":"mg/dL", "BloodPressure":"mmHg",
    "SkinThickness":"mm", "Insulin":"μU/mL", "BMI":"kg/m²",
    "DiabetesPedigreeFunction":"", "Age":"years",
    "age":"years", "sex":"", "cp":"", "trestbps":"mmHg", "chol":"mg/dL",
    "fbs":"", "restecg":"", "thalach":"bpm", "exang":"", "oldpeak":"mm",
    "slope":"", "ca":"", "thal":"",
    "Total_Bilirubin":"mg/dL", "Direct_Bilirubin":"mg/dL",
    "Alkaline_Phosphotase":"IU/L", "Alamine_Aminotransferase":"IU/L",
    "Aspartate_Aminotransferase":"IU/L", "Total_Protiens":"g/dL",
    "Albumin":"g/dL", "Albumin_and_Globulin_Ratio":"", "Gender":"",
}

DISEASE_LABEL = {"diabetes": "diabetes", "heart": "heart disease", "liver": "liver disease"}


def inject_predictor_css():
    """Inject shared CSS for prediction result display."""
    st.markdown("""
    <style>
    .risk-card {
        border-radius: 16px;
        padding: 1.5rem;
        text-align: center;
        margin: 1rem 0;
    }
    .risk-score-big {
        font-size: 3.5rem;
        font-weight: 900;
        letter-spacing: -2px;
    }
    .risk-tier-badge {
        display: inline-block;
        padding: 0.5rem 1.5rem;
        border-radius: 50px;
        font-weight: 700;
        font-size: 1.1rem;
        letter-spacing: 1px;
        margin-top: 0.5rem;
    }
    .shap-reason-box {
        background: linear-gradient(145deg, #0d1117, #161b22);
        border: 1px solid rgba(0,212,255,0.12);
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin: 0.5rem 0;
    }
    .shap-feature-name {
        font-weight: 700;
        color: #00d4ff;
        font-size: 0.95rem;
    }
    .shap-sentence {
        color: #d4d8e8;
        font-size: 0.85rem;
        margin-top: 0.3rem;
        line-height: 1.5;
    }
    .shap-direction-up { color: #ef4444; }
    .shap-direction-down { color: #10b981; }
    </style>
    """, unsafe_allow_html=True)


def run_prediction(patient_dict, disease):
    """
    Run prediction + SHAP explanation for a single patient.
    Returns dict with risk_score, risk_tier, top_features, shap Explanation.
    """
    from utils.explain import explain_prediction
    result = explain_prediction(patient_dict, disease)
    return result


def render_gauge(risk_score, tier_label, tier_color):
    """Render an animated Plotly gauge chart."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=risk_score * 100,
        number={"suffix": "%", "font": {"size": 48, "color": tier_color}},
        delta={"reference": 50, "increasing": {"color": "#ef4444"}, "decreasing": {"color": "#10b981"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 2, "tickcolor": "#2d3748",
                     "dtick": 10, "tickfont": {"size": 11, "color": "#8b92a8"}},
            "bar": {"color": tier_color, "thickness": 0.3},
            "bgcolor": "#0d1117",
            "borderwidth": 2,
            "bordercolor": "#1e2533",
            "steps": [
                {"range": [0, 30], "color": "rgba(16,185,129,0.12)"},
                {"range": [30, 55], "color": "rgba(245,158,11,0.12)"},
                {"range": [55, 80], "color": "rgba(249,115,22,0.12)"},
                {"range": [80, 100], "color": "rgba(239,68,68,0.12)"},
            ],
            "threshold": {
                "line": {"color": tier_color, "width": 4},
                "thickness": 0.8,
                "value": risk_score * 100,
            },
        },
        title={"text": f"<b>{tier_label} RISK</b>", "font": {"size": 18, "color": tier_color}},
    ))
    fig.update_layout(
        paper_bgcolor="#07080d",
        plot_bgcolor="#07080d",
        font={"color": "#d4d8e8", "family": "Inter"},
        height=320,
        margin=dict(l=30, r=30, t=60, b=20),
    )
    return fig


def display_results(result, disease):
    """Display full prediction results with SHAP visualizations."""
    inject_predictor_css()

    risk_score = result["risk_score"]
    tier_label, tier_color, tier_icon = get_risk_tier(risk_score)
    top_features = result["top_features"]

    # ── Risk Score + Gauge ──────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 🎯 Prediction Results")

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.markdown(f"""
        <div class="risk-card" style="background:linear-gradient(145deg, {tier_color}11, {tier_color}05);
             border:2px solid {tier_color}40;">
            <div style="font-size:0.85rem;color:#8b92a8;text-transform:uppercase;letter-spacing:1px;font-weight:600;">
                {DISEASE_LABEL[disease].title()} Risk Score
            </div>
            <div class="risk-score-big" style="color:{tier_color};">
                {risk_score*100:.1f}%
            </div>
            <div class="risk-tier-badge" style="background:{tier_color}22;color:{tier_color};border:1px solid {tier_color}55;">
                {tier_icon} {tier_label}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Metric
        st.metric(
            label="Risk Probability",
            value=f"{risk_score:.4f}",
            delta=f"{(risk_score - 0.5)*100:+.1f}% from baseline",
            delta_color="inverse",
        )

    with col2:
        gauge_fig = render_gauge(risk_score, tier_label, tier_color)
        st.plotly_chart(gauge_fig, use_container_width=True)

    # ── Top-3 SHAP Reasons ──────────────────────────────────────────────────────
    st.markdown("### 🔍 Top 3 Contributing Factors (SHAP)")

    reason_cols = st.columns(3, gap="medium")
    for i, feat in enumerate(top_features[:3]):
        direction_class = "shap-direction-up" if feat["direction"] == "increases" else "shap-direction-down"
        direction_arrow = "↑" if feat["direction"] == "increases" else "↓"
        unit_str = f" {feat['unit']}" if feat.get('unit') else ""

        with reason_cols[i]:
            st.markdown(f"""
            <div class="shap-reason-box">
                <div class="shap-feature-name">
                    #{i+1} {feat['feature']}
                </div>
                <div style="font-size:1.5rem;font-weight:800;color:#e4e8f4;margin:0.3rem 0;">
                    {feat['value']:.2f}<span style="font-size:0.75rem;color:#6b7280;">{unit_str}</span>
                </div>
                <div class="shap-sentence">
                    <span class="{direction_class}" style="font-weight:700;">{direction_arrow} {feat['direction'].upper()}</span> risk
                    by <strong>{abs(feat['shap_value'])*100:.1f}%</strong>
                </div>
                <div style="color:#6b7280;font-size:0.75rem;margin-top:0.4rem;">
                    SHAP value: {feat['shap_value']:+.4f}
                </div>
            </div>
            """, unsafe_allow_html=True)

    # ── SHAP Waterfall Plot ─────────────────────────────────────────────────────
    st.markdown("### 📊 SHAP Waterfall Plot")
    if result.get("shap_waterfall_plot"):
        img_bytes = base64.b64decode(result["shap_waterfall_plot"])
        st.image(img_bytes, caption=f"SHAP Waterfall — {disease.capitalize()} Patient", use_container_width=True)

    # ── Download Report ─────────────────────────────────────────────────────────
    st.markdown("### 📄 Download Report")
    report_text = _generate_text_report(result, disease)
    st.download_button(
        label="📥 Download Prediction Report (TXT)",
        data=report_text,
        file_name=f"medisense_{disease}_report.txt",
        mime="text/plain",
        use_container_width=True,
    )


def _generate_text_report(result, disease):
    """Generate a plain-text summary report for download."""
    tier_label, _, _ = get_risk_tier(result["risk_score"])
    lines = [
        "=" * 60,
        "MEDISENSE AI — PREDICTION REPORT",
        "=" * 60,
        f"Disease:     {disease.upper()}",
        f"Risk Score:  {result['risk_score']:.4f} ({result['risk_score']*100:.1f}%)",
        f"Risk Tier:   {tier_label}",
        "",
        "-" * 40,
        "TOP CONTRIBUTING FACTORS (SHAP)",
        "-" * 40,
    ]
    for i, feat in enumerate(result["top_features"], 1):
        lines.append(f"  {i}. {feat['sentence']}")

    lines.extend([
        "",
        "-" * 40,
        "DISCLAIMER",
        "-" * 40,
        "This prediction is for research and educational purposes only.",
        "It is NOT a clinical diagnosis. Always consult a qualified",
        "healthcare professional for medical advice.",
        "",
        "=" * 60,
        "Generated by MediSense AI v4.0",
        "=" * 60,
    ])
    return "\n".join(lines)
