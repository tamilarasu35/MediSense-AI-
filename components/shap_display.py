"""
shap_display.py
MediSense AI — Plain-English SHAP Feature Explanation Display
"""

import streamlit as st

def render_shap_reasons(top_features: list):
    """
    Renders Top SHAP feature contributions as plain-English cards for doctors.
    """
    st.markdown('<div class="section-header">🔍 Top Clinical Risk Drivers (SHAP Explanations)</div>', unsafe_allow_html=True)
    
    for feat in top_features:
        sentence = feat.get("sentence", "")
        direction = feat.get("direction", "increases")
        card_class = "reason-card-increase" if direction == "increases" else "reason-card-decrease"
        icon = "🔺" if direction == "increases" else "🔻"
        
        st.markdown(f"""
        <div class="reason-card {card_class}">
            {icon} <strong>{sentence}</strong>
        </div>
        """, unsafe_allow_html=True)
