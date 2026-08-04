"""
2_🩸_Diabetes.py
MediSense AI — Diabetes Risk Predictor Page
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import time
import os, sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from utils.explain import explain_prediction
from components.styles import inject_styles

st.set_page_config(page_title="Diabetes Predictor — MediSense AI", page_icon="🩸", layout="wide")
inject_styles()

# Page header
st.markdown("""
<div style="text-align: center; margin-bottom: 24px;">
    <span style="font-size: 42px;">🩸</span>
    <h1 style="font-size: 36px; font-weight: 800; color: #EF4444; margin: 4px 0;">Diabetes Risk Predictor</h1>
    <p style="font-size: 15px; color: #94A3B8; max-width: 680px; margin: 0 auto; line-height: 1.6;">
        Analyses 8 clinical measurements to estimate Type 2 Diabetes risk based on glucose metabolism, body composition, and family history.
    </p>
</div>
""", unsafe_allow_html=True)

# What the model looks for — doctor context
with st.expander("ℹ️ What does this model measure?", expanded=False):
    st.markdown("""
    This model was trained on real hospital patient records. It looks for physiological patterns that consistently appear in confirmed diabetes cases.
    
    The **top 3 signals** it evaluates:
    - 🔴 **Glucose above 140 mg/dL** — strongest single predictor of impaired glucose tolerance / diabetes.
    - 🔴 **BMI above 30 kg/m²** combined with high glucose — significantly elevates insulin resistance risk.
    - 🟡 **Age above 45** with elevated glucose — worsens metabolic risk profile.
    
    *The model is designed as a clinical decision support tool and does not replace professional medical judgement.*
    """)

st.markdown('<div class="section-header">📋 Patient Lab Values</div>', unsafe_allow_html=True)

with st.form("diabetes_form"):
    col1, col2 = st.columns(2, gap="large")

    with col1:
        glucose = st.number_input(
            "Glucose (mg/dL)",
            min_value=0, max_value=300, value=120,
            help="Normal: 70–99 mg/dL | Pre-diabetic: 100–125 | Diabetic: ≥ 126"
        )
        bmi = st.number_input(
            "BMI (kg/m²)",
            min_value=0.0, max_value=70.0, value=25.0, step=0.1,
            help="Normal: 18.5–24.9 | Overweight: 25–29.9 | Obese: ≥ 30"
        )
        blood_pressure = st.number_input(
            "Blood Pressure — diastolic (mmHg)",
            min_value=0, max_value=180, value=72,
            help="Normal: 60–80 mmHg"
        )
        insulin = st.number_input(
            "Insulin (μU/mL)",
            min_value=0, max_value=900, value=80,
            help="Normal fasting: 2–25 μU/mL"
        )

    with col2:
        age = st.number_input(
            "Age (years)",
            min_value=1, max_value=120, value=35
        )
        pregnancies = st.number_input(
            "Number of Pregnancies",
            min_value=0, max_value=20, value=0,
            help="Enter 0 for male patients"
        )
        pedigree = st.number_input(
            "Diabetes Pedigree Function",
            min_value=0.0, max_value=2.5, value=0.35, format="%.2f",
            help="Family history score. Higher = stronger family history. Typical range: 0.08–2.42"
        )
        skin_thickness = st.number_input(
            "Skin Thickness — triceps (mm)",
            min_value=0, max_value=100, value=20,
            help="Normal: 10–40 mm"
        )

    # Flag abnormal values before predict
    warnings = []
    if glucose > 125:
        warnings.append(f"⚠️ Glucose {glucose} mg/dL is above diabetic threshold (≥ 126 mg/dL)")
    if bmi >= 30:
        warnings.append(f"⚠️ BMI {bmi} kg/m² is in the obese range (≥ 30 kg/m²)")
    if insulin > 166:
        warnings.append(f"⚠️ Insulin {insulin} μU/mL is significantly elevated (> 166 μU/mL)")

    if warnings:
        for w in warnings:
            st.warning(w)

    submitted = st.form_submit_button(
        "🔍 Run Diabetes Prediction",
        use_container_width=True,
        type="primary"
    )

# Results Section
if submitted:
    with st.spinner("Analysing patient data..."):
        time.sleep(0.3)
        patient = {
            "Pregnancies": pregnancies,
            "Glucose": glucose,
            "BloodPressure": blood_pressure,
            "SkinThickness": skin_thickness,
            "Insulin": insulin,
            "BMI": bmi,
            "DiabetesPedigreeFunction": pedigree,
            "Age": age
        }
        start_time = time.time()
        result = explain_prediction(patient, 'diabetes')
        elapsed_ms = round((time.time() - start_time) * 1000)

    risk_pct = round(result['risk_score'] * 100)
    tier = result['risk_tier']
    tier_color = {
        'CRITICAL': '#DC2626',
        'HIGH': '#EA580C',
        'MODERATE': '#D97706',
        'LOW': '#16A34A'
    }[tier]
    tier_emoji = {
        'CRITICAL': '🔴',
        'HIGH': '🟠',
        'MODERATE': '🟡',
        'LOW': '🟢'
    }[tier]

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">📊 Prediction Result</div>', unsafe_allow_html=True)

    col1, col2 = st.columns([1, 2])
    with col1:
        # Gauge chart
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=risk_pct,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "Diabetes Risk %", 'font': {'color': '#94A3B8', 'size': 13}},
            number={'suffix': "%", 'font': {'color': tier_color, 'size': 42, 'weight': 700}},
            gauge={
                'axis': {'range': [0, 100], 'tickcolor': '#475569'},
                'bar': {'color': tier_color},
                'bgcolor': '#1A2235',
                'bordercolor': '#1E293B',
                'steps': [
                    {'range': [0, 30], 'color': '#14532D'},
                    {'range': [30, 55], 'color': '#713F12'},
                    {'range': [55, 80], 'color': '#7C2D12'},
                    {'range': [80, 100], 'color': '#450A0A'}
                ],
                'threshold': {
                    'line': {'color': 'white', 'width': 3},
                    'thickness': 0.8, 'value': risk_pct
                }
            }
        ))
        fig.update_layout(
            height=240, margin=dict(t=30, b=0, l=20, r=20),
            paper_bgcolor='rgba(0,0,0,0)',
            font_color='#F1F5F9'
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown(f"""
        <div class="result-box">
            <div style="font-size: 11px; color: #94A3B8; letter-spacing: 1.5px; text-transform: uppercase;">RISK ASSESSMENT</div>
            <div style="font-size: 48px; font-weight: 800; color: {tier_color}; margin: 4px 0; line-height: 1;">{risk_pct}%</div>
            <div style="margin-bottom: 12px;"><span class="badge-{tier.lower()}">{tier_emoji} {tier} RISK</span></div>
            <div style="font-size: 13px; color: #CBD5E1;">Model: <strong>Random Forest / XGBoost</strong> · <code>{elapsed_ms}ms</code> inference</div>
            <hr style="border-color: #1E293B; margin: 12px 0;">
            <div style="font-size: 12px; color: #94A3B8;">⚕️ This score is a decision support tool. Final diagnosis requires clinical correlation.</div>
        </div>
        """, unsafe_allow_html=True)

    # SHAP Explanation Section
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">🔍 Why did the model give this score?</div>', unsafe_allow_html=True)

    st.markdown("""
    <p style="font-size: 13px; color: #94A3B8; margin-bottom: 16px;">
        Each row below shows key clinical measurements from the patient's report. 
        A <span style="color:#EF4444; font-weight:600;">red card (↑)</span> means the value increases diabetes risk. 
        A <span style="color:#16A34A; font-weight:600;">green card (↓)</span> means it reduces risk.
    </p>
    """, unsafe_allow_html=True)

    # SHAP reason cards
    for feature in result['top_features']:
        direction = feature['direction']
        card_class = "reason-card-increase" if direction == 'increases' else "reason-card-decrease"
        arrow = '↑' if direction == 'increases' else '↓'
        st.markdown(f"""
        <div class="reason-card {card_class}">
            <strong>{arrow} {feature['feature']}: {feature['value']} {feature.get('unit','')}</strong><br>
            <span style="font-size: 13px; color: #CBD5E1;">{feature['sentence']}</span>
        </div>
        """, unsafe_allow_html=True)

    # SHAP bar chart
    features = result['top_features']
    names = [f['feature'] for f in features]
    values = [f['shap_value'] for f in features]
    colors = ['#EF4444' if v > 0 else '#16A34A' for v in values]

    fig2 = go.Figure(go.Bar(
        x=values, y=names,
        orientation='h',
        marker_color=colors,
        text=[f"{'+' if v > 0 else ''}{v:.3f}" for v in values],
        textposition='outside',
        textfont={'color': '#F1F5F9', 'size': 12}
    ))
    fig2.update_layout(
        title={'text': 'Feature contribution to diabetes risk score (SHAP Values)', 'font': {'color': '#94A3B8', 'size': 13}},
        xaxis={'title': 'Impact on risk score', 'color': '#475569', 'gridcolor': '#1E293B'},
        yaxis={'color': '#F1F5F9'},
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='#111827',
        height=280,
        margin=dict(l=140, r=80, t=40, b=40),
        font_color='#F1F5F9'
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.caption("Chart reads left to right: values to the right of center increase diabetes risk, values to the left reduce it.")

    # Store in session for All Diseases page
    st.session_state['diabetes_result'] = {
        'risk_pct': risk_pct,
        'tier': tier,
        'tier_color': tier_color,
        'patient': patient,
        'result': result
    }
    st.success("✓ Diabetes prediction complete. Navigate to 'All Diseases' page to see combined view.")
