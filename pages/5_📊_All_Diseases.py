"""
5_📊_All_Diseases.py
MediSense AI — Complete Patient Risk Profile (Combined View)
"""

import streamlit as st
import plotly.graph_objects as go
import os, sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from components.styles import inject_styles

st.set_page_config(page_title="Complete Patient Risk Profile — MediSense AI", page_icon="📊", layout="wide")
inject_styles()

st.markdown("""
<div style="text-align: center; margin-bottom: 24px;">
    <span style="font-size: 42px;">📊</span>
    <h1 style="font-size: 36px; font-weight: 800; color: #06B6D4; margin: 4px 0;">Complete Patient Risk Profile</h1>
    <p style="font-size: 15px; color: #94A3B8; max-width: 680px; margin: 0 auto; line-height: 1.6;">
        All three disease predictions for one patient — run each disease predictor in the sidebar first, then view the combined clinical assessment here.
    </p>
</div>
""", unsafe_allow_html=True)

# Retrieve results from session state
d = st.session_state.get('diabetes_result')
h = st.session_state.get('heart_result')
l = st.session_state.get('liver_result')

if not any([d, h, l]):
    st.info("""
    👈 **No predictions generated yet.**
    
    Please navigate to the individual disease predictor pages (**Diabetes**, **Heart Disease**, **Liver Disease**) in the sidebar, enter the patient's measurements, and click **Predict**. Then return here to view the combined risk profile.
    """)
    st.stop()

# Summary cards row
st.markdown('<div class="section-header">📊 Risk Summary — All Diseases</div>', unsafe_allow_html=True)

diseases = [
    ('🩸 Diabetes', d, '#EF4444'),
    ('❤️ Heart Disease', h, '#F43F5E'),
    ('🫀 Liver Disease', l, '#F59E0B')
]

cols = st.columns(3)
for i, (name, data, color) in enumerate(diseases):
    with cols[i]:
        if data:
            pct = data['risk_pct']
            tier = data['tier']
            tc = data['tier_color']
            tier_emoji = {
                'CRITICAL': '🔴',
                'HIGH': '🟠',
                'MODERATE': '🟡',
                'LOW': '🟢'
            }[tier]
            st.markdown(f"""
            <div class="metric-card" style="border-top: 4px solid {color};">
                <div style="font-size: 16px; font-weight: 700; color: #F1F5F9; margin-bottom: 4px;">{name}</div>
                <div class="metric-number" style="color: {tc}; margin: 8px 0;">{pct}%</div>
                <div><span class="badge-{tier.lower()}">{tier_emoji} {tier}</span></div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="metric-card" style="border-top: 4px solid #334155; opacity: 0.6;">
                <div style="font-size: 16px; font-weight: 700; color: #64748B; margin-bottom: 4px;">{name}</div>
                <div class="metric-number" style="color: #64748B; margin: 8px 0; font-size: 24px;">Not run yet</div>
                <div style="font-size: 12px; color: #475569;">Run predictor from sidebar</div>
            </div>
            """, unsafe_allow_html=True)

# Overall assessment banner
complete = [x for x in [d, h, l] if x]
if complete:
    worst = max(complete, key=lambda x: x['risk_pct'])
    worst_pct = worst['risk_pct']
    worst_tier = worst['tier']
    tc = worst['tier_color']

    recommendation = (
        "Immediate clinical review recommended across all flagged conditions."
        if worst_pct >= 80 else
        "Schedule follow-up investigations for flagged conditions."
        if worst_pct >= 55 else
        "Routine monitoring recommended."
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"""
    <div class="result-box" style="border-left: 6px solid {tc};">
        <div style="font-size: 11px; color: #94A3B8; letter-spacing: 1.5px; text-transform: uppercase;">OVERALL PATIENT ASSESSMENT</div>
        <div style="font-size: 22px; font-weight: 700; color: #F1F5F9; margin: 8px 0;">
            This patient's highest risk is <span style="color: {tc}; font-weight: 800;">{worst_tier} ({worst_pct}%)</span>.
        </div>
        <div style="font-size: 14px; color: #CBD5E1; line-height: 1.6;">
            {recommendation}
        </div>
    </div>
    """, unsafe_allow_html=True)

# Radar chart — all 3 risks visualised
if len(complete) > 1:
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">🌐 Risk Comparison — Radar View</div>', unsafe_allow_html=True)
    st.caption("This chart shows all 3 disease risks for this patient at a glance. The larger the shaded area, the higher the overall disease burden.")

    names = ['Diabetes', 'Heart Disease', 'Liver Disease']
    values = [
        d['risk_pct'] if d else 0,
        h['risk_pct'] if h else 0,
        l['risk_pct'] if l else 0
    ]
    values_closed = values + [values[0]]
    names_closed = names + [names[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values_closed, theta=names_closed,
        fill='toself',
        fillcolor='rgba(59,130,246,0.15)',
        line=dict(color='#3B82F6', width=2),
        name='Patient Risk'
    ))
    fig.add_trace(go.Scatterpolar(
        r=[50, 50, 50, 50], theta=names_closed,
        line=dict(color='#D97706', width=1, dash='dot'),
        name='MODERATE threshold (50%)',
        mode='lines'
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True, range=[0, 100],
                tickcolor='#475569',
                gridcolor='#1E293B',
                color='#94A3B8'
            ),
            angularaxis=dict(
                gridcolor='#1E293B',
                color='#F1F5F9'
            )
        ),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=380,
        legend=dict(
            font=dict(color='#94A3B8'),
            bgcolor='rgba(0,0,0,0)'
        ),
        font_color='#F1F5F9'
    )
    st.plotly_chart(fig, use_container_width=True)

# Combined SHAP summary
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="section-header">🔍 Key Drivers — All Diseases</div>', unsafe_allow_html=True)
st.caption("The single most important measurement driving risk for each evaluated condition:")

for name, data, color in diseases:
    if data and data['result']['top_features']:
        top = data['result']['top_features'][0]
        arrow = '↑' if top['direction'] == 'increases' else '↓'
        card_class = "reason-card-increase" if top['direction'] == 'increases' else "reason-card-decrease"
        st.markdown(f"""
        <div class="reason-card {card_class}">
            <strong>{name} — Top Driver: {arrow} {top['feature']} ({top['value']} {top.get('unit','')})</strong><br>
            <span style="font-size: 13px; color: #CBD5E1;">{top['sentence']}</span>
        </div>
        """, unsafe_allow_html=True)
