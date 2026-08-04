"""
6_📈_Model_Performance.py
MediSense AI — Model Performance & Clinical Benchmark Evidence
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os, sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from components.styles import inject_styles

st.set_page_config(page_title="Model Performance — MediSense AI", page_icon="📈", layout="wide")
inject_styles()

st.markdown("""
<div style="text-align: center; margin-bottom: 24px;">
    <span style="font-size: 42px;">📈</span>
    <h1 style="font-size: 36px; font-weight: 800; color: #3B82F6; margin: 4px 0;">Model Performance & Benchmark Evidence</h1>
    <p style="font-size: 15px; color: #94A3B8; max-width: 680px; margin: 0 auto; line-height: 1.6;">
        How accurate are our models? We evaluated 18 machine learning models (6 algorithms × 3 diseases) and selected the optimal architecture for each condition.
    </p>
</div>
""", unsafe_allow_html=True)

# Load benchmark CSV from Phase 2
bench_path = os.path.join(BASE_DIR, 'benchmark_results.csv')

if not os.path.exists(bench_path):
    st.error("benchmark_results.csv file not found.")
    st.stop()

df = pd.read_csv(bench_path)

# Key metrics highlight
st.markdown('<div class="section-header">🏆 Best Model Per Disease</div>', unsafe_allow_html=True)

best = df[df['is_best'] == True]
cols = st.columns(3)
colors = ['#EF4444', '#F43F5E', '#F59E0B']

for i, row in enumerate(best.itertuples()):
    with cols[i]:
        color = colors[i % len(colors)]
        st.markdown(f"""
        <div class="metric-card" style="border-top: 4px solid {color};">
            <div style="font-size: 16px; font-weight: 700; color: #F1F5F9;">{row.Disease.title()} Predictor</div>
            <div style="font-size: 11px; color: #10B981; font-weight: 600; text-transform: uppercase; margin: 4px 0;">BEST MODEL: {row.Algorithm}</div>
            <div class="metric-number" style="color: {color}; margin: 8px 0;">{row.AUC_ROC:.2f}</div>
            <div style="font-size: 11px; color: #94A3B8; letter-spacing: 1px;">AUC-ROC SCORE</div>
            <hr style="border-color: #1E293B; margin: 12px 0;">
            <div style="display: flex; justify-content: space-around; font-size: 12px; color: #CBD5E1;">
                <div><strong>F1:</strong> {row.F1:.2f}</div>
                <div><strong>Recall:</strong> {row.Recall:.2f}</div>
                <div><strong>Acc:</strong> {row.Accuracy:.2f}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# What these metrics mean — for doctors
with st.expander("ℹ️ What do these numbers mean?", expanded=False):
    st.markdown("""
    - **AUC-ROC (Area Under ROC Curve)** — Measures how effectively the model separates disease cases from healthy patients. `1.0` = perfect discrimination, `0.5` = random guess. Our deployed models achieve **0.85–0.94**.
    - **Recall (Sensitivity)** — Out of all actual sick patients, what percentage did the model correctly flag? High recall means fewer missed diagnoses. *This is the most critical metric in clinical decision support to prevent missed high-risk cases.*
    - **F1 Score** — The harmonic mean balancing precision (avoiding false alarms) and recall (catching real cases).
    """)

# Full 18-model comparison chart
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="section-header">📊 All 18 Models — AUC-ROC Comparison</div>', unsafe_allow_html=True)
st.caption("We evaluated 6 classification algorithms for each disease and selected the top performer. This chart shows why.")

fig = px.bar(
    df, x='Algorithm', y='AUC_ROC',
    color='Disease', barmode='group',
    color_discrete_map={
        'diabetes': '#EF4444',
        'heart': '#F43F5E',
        'liver': '#F59E0B'
    },
    text='AUC_ROC'
)
fig.update_traces(
    texttemplate='%{text:.2f}',
    textposition='outside',
    textfont_color='#F1F5F9'
)
fig.update_layout(
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='#111827',
    xaxis=dict(color='#94A3B8', gridcolor='#1E293B'),
    yaxis=dict(color='#94A3B8', gridcolor='#1E293B', range=[0, 1.1]),
    legend=dict(font=dict(color='#94A3B8'), bgcolor='rgba(0,0,0,0)'),
    height=380,
    font_color='#F1F5F9',
    margin=dict(t=20)
)
st.plotly_chart(fig, use_container_width=True)

# Full benchmark table
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="section-header">📋 Full Benchmark Table</div>', unsafe_allow_html=True)
st.caption("Every model evaluated across 6 standardized performance metrics.")

st.dataframe(
    df.style.highlight_max(
        subset=['AUC_ROC', 'F1', 'Recall'],
        color='#1A3A2A'
    ),
    use_container_width=True
)
