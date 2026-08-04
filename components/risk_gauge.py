"""
risk_gauge.py
MediSense AI — Plotly Risk Gauge Component
"""

import plotly.graph_objects as go

def render_risk_gauge(risk_score: float, disease_name: str = "Disease"):
    """
    Renders a Plotly indicator gauge chart for risk score [0.0 - 1.0].
    """
    pct = round(risk_score * 100, 1)

    if risk_score >= 0.80:
        color = "#DC2626"  # CRITICAL
        tier = "CRITICAL"
    elif risk_score >= 0.55:
        color = "#EA580C"  # HIGH
        tier = "HIGH"
    elif risk_score >= 0.30:
        color = "#D97706"  # MODERATE
        tier = "MODERATE"
    else:
        color = "#16A34A"  # LOW
        tier = "LOW"

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=pct,
        number={'suffix': "%", 'font': {'size': 38, 'color': '#F1F5F9', 'family': 'Inter'}},
        title={'text': f"{disease_name.capitalize()} Risk Score", 'font': {'size': 14, 'color': '#94A3B8'}},
        gauge={
            'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "#475569"},
            'bar': {'color': color, 'thickness': 0.3},
            'bgcolor': "#111827",
            'borderwidth': 1,
            'bordercolor': "#1E293B",
            'steps': [
                {'range': [0, 30], 'color': 'rgba(22, 163, 74, 0.15)'},
                {'range': [30, 55], 'color': 'rgba(217, 119, 6, 0.15)'},
                {'range': [55, 80], 'color': 'rgba(234, 88, 12, 0.15)'},
                {'range': [80, 100], 'color': 'rgba(220, 38, 38, 0.15)'}
            ],
        }
    ))

    fig.update_layout(
        height=220,
        margin=dict(l=20, r=20, t=40, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
    )

    return fig, tier
