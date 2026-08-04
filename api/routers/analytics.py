"""
analytics.py
MediSense AI — Phase 6: Analytics Router

Endpoints:
  GET /analytics/summary — Hospital-wide aggregated prediction statistics
"""

import os
import sys
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from api.database import get_db
from api.db_models import Patient, Prediction

router = APIRouter(tags=["Analytics"])


@router.get(
    "/analytics/summary",
    summary="Hospital-wide aggregated prediction statistics (last 30 days)",
)
def get_analytics_summary(db: Session = Depends(get_db)):
    """
    Returns:
    - Risk tier distribution per disease (last 30 days)
    - Daily prediction count + tier breakdown (stacked bar chart data)
    - Top 5 highest-SHAP features across CRITICAL patients
    - Total prediction and patient counts
    """
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)

    all_preds = (
        db.query(Prediction)
        .filter(Prediction.predicted_at >= thirty_days_ago)
        .all()
    )

    # Risk tier distribution per disease
    risk_distribution = {
        "diabetes": {"LOW": 0, "MODERATE": 0, "HIGH": 0, "CRITICAL": 0},
        "heart":    {"LOW": 0, "MODERATE": 0, "HIGH": 0, "CRITICAL": 0},
        "liver":    {"LOW": 0, "MODERATE": 0, "HIGH": 0, "CRITICAL": 0},
    }

    # Daily prediction counts keyed by date string
    daily_map: dict = defaultdict(
        lambda: {"LOW": 0, "MODERATE": 0, "HIGH": 0, "CRITICAL": 0, "total": 0}
    )

    # SHAP feature prevalence in CRITICAL patients
    feature_counts: dict = defaultdict(int)

    for pred in all_preds:
        disease = pred.disease
        tier = pred.risk_tier

        if disease in risk_distribution and tier in risk_distribution[disease]:
            risk_distribution[disease][tier] += 1

        # Daily bucketing
        if pred.predicted_at:
            pred_dt = pred.predicted_at
            if pred_dt.tzinfo is None:
                pred_dt = pred_dt.replace(tzinfo=timezone.utc)
            day_key = pred_dt.strftime("%Y-%m-%d")
            if tier in daily_map[day_key]:
                daily_map[day_key][tier] += 1
            daily_map[day_key]["total"] += 1

        # SHAP feature tally for CRITICAL patients
        if tier == "CRITICAL" and pred.shap_json:
            for feat in pred.shap_json:
                if isinstance(feat, dict) and "feature" in feat:
                    feature_counts[feat["feature"]] += 1

    # Sort daily counts chronologically
    daily_counts = [
        {"date": k, **v}
        for k, v in sorted(daily_map.items())
    ]

    # Top 5 features
    top_features = sorted(
        [{"feature": k, "count": v} for k, v in feature_counts.items()],
        key=lambda x: x["count"],
        reverse=True,
    )[:5]

    total_patients = db.query(Patient).count()

    return {
        "risk_distribution": risk_distribution,
        "daily_counts": daily_counts,
        "top_features": top_features,
        "total_predictions": len(all_preds),
        "total_patients": total_patients,
    }
