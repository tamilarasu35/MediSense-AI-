"""
4_🫀_Liver_Disease.py
MediSense AI — Liver Disease Risk Predictor Page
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

st.set_page_config(page_title="Liver Disease Predictor — MediSense AI", page_icon="🫀", layout="wide")
inject_styles()

# Page header
st.markdown("""
<div style="text-align: center; margin-bottom: 24px;">
    <span style="font-size: 42px;">🫀</span>
    <h1 style="font-size: 36px; font-weight: 800; color: #F59E0B; margin: 4px 0;">Liver Disease Risk Predictor</h1>
    <p style="font-size: 15px; color: #94A3B8; max-width: 680px; margin: 0 auto; line-height: 1.6;">
        Analyses 10 liver function test (LFT) values to detect liver disease. Focuses on enzyme elevation and protein synthesis markers.
    </p>
</div>
""", unsafe_allow_html=True)

# What the model looks for — doctor context
with st.expander("ℹ️ What does this model measure?", expanded=False):
    st.markdown("""
    This model was trained on real patient data from our hospital. It looks for serum biomarkers associated with hepatocellular injury and biliary stasis.
    
    The **top 3 signals** it evaluates:
    - 🔴 **ALT (SGPT) > 56 IU/L** — primary marker of acute or chronic liver cell damage.
    - 🔴 **Total Bilirubin > 1.2 mg/dL** — key signal of impaired hepatic clearance or bile duct obstruction.
    - 🟡 **Low Albumin < 3.5 g/dL** — marker of impaired hepatic protein synthesis capacity.
    
    *The model is designed as a clinical decision support tool and does not replace professional medical judgement.*
    """)

st.markdown('<div class="section-header">📋 Patient Liver Function Test (LFT) Values</div>', unsafe_allow_html=True)

with st.form("liver_form"):
    col1, col2 = st.columns(2, gap="large")

    with col1:
        age = st.number_input(
            "Age (years)",
            min_value=1, max_value=120, value=40,
            help="Patient age in years"
        )
        gender = st.selectbox(
            "Gender",
            options=[1, 0],
            format_func=lambda x: "Male (1)" if x == 1 else "Female (0)",
            help="Patient biological gender"
        )
        total_bili = st.number_input(
            "Total Bilirubin (mg/dL)",
            min_value=0.1, max_value=30.0, value=1.0, step=0.1, format="%.1f",
            help="Normal: 0.2–1.2 mg/dL | Elevated: > 1.2 mg/dL"
        )
        direct_bili = st.number_input(
            "Direct Bilirubin (mg/dL)",
            min_value=0.1, max_value=15.0, value=0.3, step=0.1, format="%.1f",
            help="Normal: 0.0–0.3 mg/dL"
        )
        alk_phos = st.number_input(
            "Alkaline Phosphatase — ALP (IU/L)",
            min_value=30, max_value=2000, value=200,
            help="Normal: 44–147 IU/L"
        )

    with col2:
        alt = st.number_input(
            "Alamine Aminotransferase — ALT / SGPT (IU/L)",
            min_value=5, max_value=1000, value=40,
            help="ALT / SGPT. Normal: 7–56 IU/L. > 56 signals hepatocyte damage"
        )
        ast = st.number_input(
            "Aspartate Aminotransferase — AST / SGOT (IU/L)",
            min_value=5, max_value=1000, value=45,
            help="AST / SGOT. Normal: 10–40 IU/L"
        )
        total_proteins = st.number_input(
            "Total Proteins (g/dL)",
            min_value=2.0, max_value=10.0, value=6.5, step=0.1, format="%.1f",
            help="Normal: 6.3–8.2 g/dL"
        )
        albumin = st.number_input(
            "Albumin (g/dL)",
            min_value=0.5, max_value=6.0, value=3.5, step=0.1, format="%.1f",
            help="Normal: 3.5–5.0 g/dL. < 3.5 signals impaired liver synthesis"
        )
        ag_ratio = st.number_input(
            "Albumin / Globulin Ratio (A/G Ratio)",
            min_value=0.1, max_value=3.0, value=1.0, step=0.05, format="%.2f",
            help="Normal: 1.0–2.5"
        )

    # Flag abnormal values before predict
    warnings = []
    if total_bili > 1.2:
        warnings.append(f"⚠️ Total Bilirubin {total_bili} mg/dL is elevated (> 1.2 mg/dL)")
    if alt > 56:
        warnings.append(f"⚠️ ALT / SGPT {alt} IU/L is elevated above normal limit (7–56 IU/L)")
    if ast > 40:
        warnings.append(f"⚠️ AST / SGOT {ast} IU/L is elevated (> 40 IU/L)")
    if albumin < 3.5:
        warnings.append(f"⚠️ Serum Albumin {albumin} g/dL is below normal range (< 3.5 g/dL)")

    if warnings:
        for w in warnings:
            st.warning(w)

    submitted = st.form_submit_button(
        "🔍 Run Liver Disease Prediction",
        use_container_width=True,
        type="primary"
    )

# Results Section
if submitted:
    with st.spinner("Analysing patient LFT data..."):
        time.sleep(0.3)
        patient = {
            "Age": age, "Gender": gender, "Total_Bilirubin": total_bili,
            "Direct_Bilirubin": direct_bili, "Alkaline_Phosphotase": alk_phos,
            "Alamine_Aminotransferase": alt, "Aspartate_Aminotransferase": ast,
            "Total_Protiens": total_proteins, "Albumin": albumin,
            "Albumin_and_Globulin_Ratio": ag_ratio
        }
        start_time = time.time()
        result = explain_prediction(patient, 'liver')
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
            title={'text': "Liver Disease Risk %", 'font': {'color': '#94A3B8', 'size': 13}},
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
        A <span style="color:#EF4444; font-weight:600;">red card (↑)</span> means the value increases liver disease risk. 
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
        title={'text': 'Feature contribution to liver disease risk score (SHAP Values)', 'font': {'color': '#94A3B8', 'size': 13}},
        xaxis={'title': 'Impact on risk score', 'color': '#475569', 'gridcolor': '#1E293B'},
        yaxis={'color': '#F1F5F9'},
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='#111827',
        height=280,
        margin=dict(l=140, r=80, t=40, b=40),
        font_color='#F1F5F9'
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.caption("Chart reads left to right: values to the right of center increase liver disease risk, values to the left reduce it.")

    # Store in session for All Diseases page
    st.session_state['liver_result'] = {
        'risk_pct': risk_pct,
        'tier': tier,
        'tier_color': tier_color,
        'patient': patient,
        'result': result
    }
    st.success("✓ Liver disease prediction complete. Navigate to 'All Diseases' page to see combined view.")
