"""
styles.py
MediSense AI — Shared CSS Injector Component
"""

import streamlit as st

def inject_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Risk tier badges */
    .badge-critical {
        background: #DC2626;
        color: #fff;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 600;
        letter-spacing: 1px;
        display: inline-block;
    }
    .badge-high {
        background: #EA580C;
        color: #fff;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 600;
        display: inline-block;
    }
    .badge-moderate {
        background: #D97706;
        color: #fff;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 600;
        display: inline-block;
    }
    .badge-low {
        background: #16A34A;
        color: #fff;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 600;
        display: inline-block;
    }

    /* Metric cards */
    .metric-card {
        background: #111827;
        border: 1px solid #1E293B;
        border-radius: 12px;
        padding: 20px 24px;
        text-align: center;
        margin-bottom: 12px;
    }
    .metric-number {
        font-size: 48px;
        font-weight: 800;
        color: #F1F5F9;
        line-height: 1;
    }
    .metric-label {
        font-size: 12px;
        color: #94A3B8;
        margin-top: 6px;
        letter-spacing: 1px;
        text-transform: uppercase;
    }

    /* Section headers */
    .section-header {
        font-size: 11px;
        letter-spacing: 3px;
        color: #475569;
        text-transform: uppercase;
        margin-bottom: 12px;
        padding-bottom: 8px;
        border-bottom: 1px solid #1E293B;
        font-weight: 700;
    }

    /* Prediction result box */
    .result-box {
        background: #111827;
        border: 1px solid #1E293B;
        border-radius: 16px;
        padding: 28px 32px;
        margin: 16px 0;
    }

    /* SHAP reason cards */
    .reason-card {
        background: #1A2235;
        border-left: 3px solid #3B82F6;
        border-radius: 0 8px 8px 0;
        padding: 12px 16px;
        margin-bottom: 8px;
        font-size: 13px;
        line-height: 1.7;
        color: #CBD5E1;
    }
    .reason-card-increase {
        border-left-color: #EF4444;
    }
    .reason-card-decrease {
        border-left-color: #10B981;
    }
    </style>
    """, unsafe_allow_html=True)
