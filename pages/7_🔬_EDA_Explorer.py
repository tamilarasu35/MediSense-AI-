"""
7_🔬_EDA_Explorer.py
MediSense AI — Exploratory Data Analysis (EDA) Dataset Explorer
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import os, sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from components.styles import inject_styles

st.set_page_config(page_title="EDA Explorer — MediSense AI", page_icon="🔬", layout="wide")
inject_styles()

st.markdown("""
<div style="text-align: center; margin-bottom: 24px;">
    <span style="font-size: 42px;">🔬</span>
    <h1 style="font-size: 36px; font-weight: 800; color: #A855F7; margin: 4px 0;">Dataset Explorer</h1>
    <p style="font-size: 15px; color: #94A3B8; max-width: 680px; margin: 0 auto; line-height: 1.6;">
        Explore the real hospital patient datasets used to train and validate our predictive models. All records are de-identified.
    </p>
</div>
""", unsafe_allow_html=True)

disease = st.selectbox(
    "Select disease dataset to explore",
    ["Diabetes", "Heart Disease", "Liver Disease"]
)

disease_map = {
    "Diabetes": os.path.join(BASE_DIR, "data", "processed", "diabetes_cleaned.csv"),
    "Heart Disease": os.path.join(BASE_DIR, "data", "processed", "heart_cleaned.csv"),
    "Liver Disease": os.path.join(BASE_DIR, "data", "processed", "liver_cleaned.csv")
}

target_map = {
    "Diabetes": "Outcome",
    "Heart Disease": "target",
    "Liver Disease": "Dataset"
}

color_map = {
    "Diabetes": "#EF4444",
    "Heart Disease": "#F43F5E",
    "Liver Disease": "#F59E0B"
}

file_path = disease_map[disease]
if not os.path.exists(file_path):
    st.error(f"Dataset file not found at {file_path}")
    st.stop()

df = pd.read_csv(file_path)
target = target_map[disease]
color = color_map[disease]

# Remap target for liver if needed (1=Disease, 2=Healthy or 0=Healthy, 1=Disease)
if target not in df.columns:
    # Try finding target column
    possible_targets = ["Outcome", "target", "Dataset", "outcome", "class"]
    for t in possible_targets:
        if t in df.columns:
            target = t
            break

# Standardize binary target representation for counting
target_vals = df[target].copy()
if set(target_vals.unique()).issubset({1, 2}):
    # Liver dataset convention: 1 = Disease, 2 = Healthy -> remap to 0=Healthy, 1=Disease
    target_binary = target_vals.map({2: 0, 1: 1})
else:
    target_binary = target_vals.map({0: 0, 1: 1})

# Dataset stats
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("Total Patients", len(df))
with c2:
    st.metric("Features Used", len(df.columns) - 1)
with c3:
    pos = int(target_binary.sum())
    st.metric("Positive Cases", f"{pos} ({round(pos / len(df) * 100)}%)")
with c4:
    st.metric("Data Source", "Real Hospital")

# Class distribution
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="section-header">📊 Disease vs Healthy — Class Distribution</div>', unsafe_allow_html=True)
st.caption("Distribution of sick vs healthy patient records in our clinical dataset.")

class_counts = target_binary.value_counts()
fig = px.bar(
    x=['Healthy (0)', 'Disease (1)'],
    y=[class_counts.get(0, 0), class_counts.get(1, 0)],
    color=['Healthy', 'Disease'],
    color_discrete_map={'Healthy': '#16A34A', 'Disease': color}
)
fig.update_layout(
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='#111827',
    showlegend=False,
    xaxis=dict(color='#94A3B8'),
    yaxis=dict(color='#94A3B8', gridcolor='#1E293B'),
    height=280,
    font_color='#F1F5F9',
    margin=dict(t=10)
)
st.plotly_chart(fig, use_container_width=True)

# Feature distributions
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="section-header">📉 Feature Distributions by Class</div>', unsafe_allow_html=True)
st.caption("Blue = healthy patients, Red/Accent = patients with disease. Where distributions separate, that measurement is a strong predictor.")

numeric_cols = df.select_dtypes(include='number').columns.tolist()
numeric_cols = [c for c in numeric_cols if c != target]

feature = st.selectbox("Select a feature to inspect", numeric_cols)

df_plot = df.copy()
df_plot['Class'] = target_binary.map({0: 'Healthy', 1: 'Disease'})

fig2 = px.histogram(
    df_plot, x=feature, color='Class',
    barmode='overlay', opacity=0.7,
    color_discrete_map={'Healthy': '#3B82F6', 'Disease': color},
    nbins=30
)
fig2.update_layout(
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='#111827',
    xaxis=dict(color='#94A3B8', gridcolor='#1E293B'),
    yaxis=dict(color='#94A3B8', gridcolor='#1E293B'),
    legend=dict(font=dict(color='#94A3B8'), bgcolor='rgba(0,0,0,0)'),
    height=300, font_color='#F1F5F9',
    margin=dict(t=10)
)
st.plotly_chart(fig2, use_container_width=True)

# Correlation heatmap
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="section-header">🔥 Correlation Heatmap</div>', unsafe_allow_html=True)
st.caption("Shows how strongly each pair of clinical measurements is related. Dark red = strong positive link; dark blue = strong negative link.")

corr = df[numeric_cols + [target]].corr()
fig3 = px.imshow(
    corr, text_auto='.2f',
    color_continuous_scale='RdBu_r',
    zmin=-1, zmax=1
)
fig3.update_layout(
    paper_bgcolor='rgba(0,0,0,0)',
    height=420, font_color='#F1F5F9',
    margin=dict(t=10)
)
st.plotly_chart(fig3, use_container_width=True)
