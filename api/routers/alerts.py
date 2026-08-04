"""
alerts.py
MediSense AI — Phase 7: Drift Alerts & Doctor Outcome Feedback Router

Endpoints:
  GET /api/alerts                                 — List recent drift alerts
  POST /api/alerts                                — Record a new drift alert
  PATCH /patient/{id}/prediction/{pred_id}/outcome — Doctor updates true outcome
"""

import sys
import os
import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from api.database import get_db
from api.db_models import DriftAlert, Prediction
from api.schemas import (
    DriftAlertCreateRequest,
    DriftAlertResponse,
    OutcomeUpdateRequest,
)

router = APIRouter(tags=["Alerts & Feedback"])


@router.get(
    "/api/alerts",
    response_model=List[DriftAlertResponse],
    summary="Get recent AUC performance drift alerts",
)
def get_alerts(db: Session = Depends(get_db)):
    alerts = db.query(DriftAlert).order_by(DriftAlert.created_at.desc()).limit(50).all()
    return alerts


@router.post(
    "/api/alerts",
    response_model=DriftAlertResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create AUC performance drift alert (used by drift monitor script)",
)
def create_alert(req: DriftAlertCreateRequest, db: Session = Depends(get_db)):
    alert = DriftAlert(
        alert_id=str(uuid.uuid4()),
        disease=req.disease,
        baseline_auc=req.baseline_auc,
        current_auc=req.current_auc,
        drift_pct=req.drift_pct,
        message=req.message,
        created_at=datetime.now(timezone.utc),
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.patch(
    "/patient/{patient_id}/prediction/{prediction_id}/outcome",
    summary="Doctor confirms or updates actual patient outcome for retraining",
)
def update_prediction_outcome(
    patient_id: str,
    prediction_id: str,
    req: OutcomeUpdateRequest,
    db: Session = Depends(get_db),
):
    pred = (
        db.query(Prediction)
        .filter(
            Prediction.prediction_id == prediction_id,
            Prediction.patient_id == patient_id,
        )
        .first()
    )

    if not pred:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Prediction {prediction_id} for patient {patient_id} not found.",
        )

    pred.true_outcome = req.true_outcome
    db.commit()

    return {
        "status": "success",
        "prediction_id": prediction_id,
        "true_outcome": req.true_outcome,
        "message": "Doctor outcome recorded for model retraining.",
    }
