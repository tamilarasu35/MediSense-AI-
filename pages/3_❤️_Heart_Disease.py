"""
3_❤️_Heart_Disease.py
MediSense AI — Heart Disease Risk Predictor Page
"""

import streamlit as st
import plotly.graph_objects as go
import time
import os, sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from utils.explain import explain_prediction
from components.styles import inject_styles

st.set_page_config(page_title="Heart Disease Predictor — MediSense AI", page_icon="❤️", layout="wide")
inject_styles()

# Page header
st.markdown("""
<div style="text-align: center; margin-bottom: 24px;">
    <span style="font-size: 42px;">❤️</span>
    <h1 style="font-size: 36px; font-weight: 800; color: #F43F5E; margin: 4px 0;">Heart Disease Risk Predictor</h1>
    <p style="font-size: 15px; color: #94A3B8; max-width: 680px; margin: 0 auto; line-height: 1.6;">
        Analyses 13 cardiac measurements including ECG readings, chest pain type, and cholesterol to estimate heart disease risk.
    </p>
</div>
""", unsafe_allow_html=True)

# What the model looks for — doctor context
with st.expander("ℹ️ What does this model measure?", expanded=False):
    st.markdown("""
    This model was trained on real patient data from our hospital. It looks for cardiovascular patterns associated with coronary artery disease and myocardial ischemia.
    
    The **top 3 signals** it evaluates:
    - 🔴 **Chest Pain Type 0 (Typical Angina)** — strongest cardiac predictor indicating exertional ischemia.
    - 🔴 **ST Depression (oldpeak > 2.0 mm)** — significant ECG abnormality signaling exercise-induced ischemia.
    - 🔴 **Major Vessels Colored (ca > 0)** — fluoroscopy indicator of coronary artery occlusion.
    
    *The model is designed as a clinical decision support tool and does not replace professional medical judgement.*
    """)

st.markdown('<div class="section-header">📋 Patient Cardiac Lab & ECG Values</div>', unsafe_allow_html=True)

with st.form("heart_form"):
    col1, col2 = st.columns(2, gap="large")

    with col1:
        age = st.number_input(
            "Age (years)",
            min_value=1, max_value=120, value=50,
            help="Patient age in years"
        )
        sex = st.selectbox(
            "Sex",
            options=[1, 0],
            format_func=lambda x: "Male (1)" if x == 1 else "Female (0)",
            help="Patient biological sex"
        )
        cp = st.selectbox(
            "Chest Pain Type (cp)",
            options=[0, 1, 2, 3],
            format_func=lambda x: [
                "0 = Typical Angina (chest pain on exertion)",
                "1 = Atypical Angina (unusual chest pain)",
                "2 = Non-Anginal Pain (not heart-related)",
                "3 = Asymptomatic (no chest pain)"
            ][x],
            help="Clinical categorization of chest pain symptoms"
        )
        trestbps = st.number_input(
            "Resting Blood Pressure (mmHg)",
            min_value=50, max_value=250, value=120,
            help="Normal: 90–120 mmHg | Stage 1 Hypertension: 130–139"
        )
        chol = st.number_input(
            "Serum Cholesterol (mg/dL)",
            min_value=100, max_value=600, value=200,
            help="Normal: < 200 mg/dL | Borderline high: 200–239 | High: ≥ 240"
        )
        fbs = st.selectbox(
            "Fasting Blood Sugar > 120 mg/dL (fbs)",
            options=[0, 1],
            format_func=lambda x: "1 = True (> 120 mg/dL)" if x == 1 else "0 = False (≤ 120 mg/dL)",
            help="Fasting blood sugar status"
        )
        restecg = st.selectbox(
            "Resting ECG Results (restecg)",
            options=[0, 1, 2],
            format_func=lambda x: [
                "0 = Normal",
                "1 = ST-T Wave Abnormality",
                "2 = Left Ventricular Hypertrophy"
            ][x],
            help="ECG baseline reading at rest"
        )

    with col2:
        thalach = st.number_input(
            "Max Heart Rate Achieved — thalach (bpm)",
            min_value=60, max_value=220, value=150,
            help="Target max heart rate: ~220 minus patient age"
        )
        exang = st.selectbox(
            "Exercise Induced Angina (exang)",
            options=[0, 1],
            format_func=lambda x: "1 = Yes (pain during exercise)" if x == 1 else "0 = No",
            help="Angina provoked by exertion"
        )
        oldpeak = st.number_input(
            "ST Depression Induced by Exercise — oldpeak (mm)",
            min_value=0.0, max_value=6.2, value=1.0, step=0.1,
            help="Normal: 0–1.0 mm. > 2.0 mm indicates significant concern"
        )
        slope = st.selectbox(
            "Slope of Peak Exercise ST Segment (slope)",
            options=[0, 1, 2],
            format_func=lambda x: [
                "0 = Upsloping",
                "1 = Flat (Ischemia risk)",
                "2 = Downsloping (High risk)"
            ][x],
            help="ST segment slope during peak exercise"
        )
        ca = st.selectbox(
            "Major Vessels Colored by Fluoroscopy (ca)",
            options=[0, 1, 2, 3, 4],
            format_func=lambda x: f"{x} vessels",
            help="Number of major coronary vessels with blockage visible under fluoroscopy"
        )
        thal = st.selectbox(
            "Thalassemia Result (thal)",
            options=[0, 1, 2, 3],
            format_func=lambda x: [
                "0 = Unknown",
                "1 = Fixed Defect (no blood flow)",
                "2 = Normal",
                "3 = Reversible Defect (partial blood flow)"
            ][x],
            help="Nuclear stress test blood flow assessment"
        )

    # Flag abnormal values before predict
    warnings = []
    if trestbps > 130:
        warnings.append(f"⚠️ Resting BP {trestbps} mmHg is elevated (> 130 mmHg)")
    if chol >= 240:
        warnings.append(f"⚠️ Cholesterol {chol} mg/dL is in high risk range (≥ 240 mg/dL)")
    if oldpeak >= 2.0:
        warnings.append(f"⚠️ ST depression {oldpeak} mm is significantly elevated (≥ 2.0 mm)")
    if ca > 0:
        warnings.append(f"⚠️ {ca} major vessels show fluoroscopic occlusion")

    if warnings:
        for w in warnings:
            st.warning(w)

    submitted = st.form_submit_button(
        "🔍 Run Heart Disease Prediction",
        use_container_width=True,
        type="primary"
    )

# Results Section
if submitted:
    with st.spinner("Analysing patient cardiac data..."):
        time.sleep(0.3)
        patient = {
            "age": age, "sex": sex, "cp": cp, "trestbps": trestbps,
            "chol": chol, "fbs": fbs, "restecg": restecg, "thalach": thalach,
            "exang": exang, "oldpeak": oldpeak, "slope": slope, "ca": ca, "thal": thal
        }
        start_time = time.time()
        result = explain_prediction(patient, 'heart')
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
            title={'text': "Heart Disease Risk %", 'font': {'color': '#94A3B8', 'size': 13}},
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
            <div style="font-size: 13px; color: #CBD5E1;">Model: <strong>Random Forest</strong> · <code>{elapsed_ms}ms</code> inference</div>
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
        A <span style="color:#EF4444; font-weight:600;">red card (↑)</span> means the value increases heart disease risk. 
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
        title={'text': 'Feature contribution to heart disease risk score (SHAP Values)', 'font': {'color': '#94A3B8', 'size': 13}},
        xaxis={'title': 'Impact on risk score', 'color': '#475569', 'gridcolor': '#1E293B'},
        yaxis={'color': '#F1F5F9'},
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='#111827',
        height=280,
        margin=dict(l=140, r=80, t=40, b=40),
        font_color='#F1F5F9'
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.caption("Chart reads left to right: values to the right of center increase heart disease risk, values to the left reduce it.")

    # Store in session for All Diseases page
    st.session_state['heart_result'] = {
        'risk_pct': risk_pct,
        'tier': tier,
        'tier_color': tier_color,
        'patient': patient,
        'result': result
    }
    st.success("✓ Heart disease prediction complete. Navigate to 'All Diseases' page to see combined view.")
