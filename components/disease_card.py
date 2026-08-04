"""
disease_card.py
MediSense AI — Disease Selector Summary Cards Component
"""

import streamlit as st

def render_disease_card(disease_key: str, title: str, icon: str, description: str, auc_score: float, border_color: str):
    """
    Renders a styled disease card for home and dashboard pages.
    """
    st.markdown(f"""
    <div style="background: #111827; border: 1px solid #1E293B; border-top: 4px solid {border_color}; border-radius: 12px; padding: 24px; text-align: center; height: 100%;">
        <div style="font-size: 42px; margin-bottom: 8px;">{icon}</div>
        <div style="font-size: 18px; font-weight: 700; color: #F1F5F9; margin-bottom: 8px;">{title}</div>
        <div style="font-size: 13px; color: #94A3B8; margin-bottom: 16px; min-height: 48px;">{description}</div>
        <div style="background: #1A2235; border-radius: 8px; padding: 8px 12px; display: inline-block;">
            <span style="font-size: 11px; color: #94A3B8; text-transform: uppercase; letter-spacing: 1px;">AUC-ROC</span><br>
            <span style="font-size: 22px; font-weight: 700; color: {border_color};">{auc_score:.1f}%</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
