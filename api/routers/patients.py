"""
patients.py
MediSense AI — Phase 5/6: Patient Router

Endpoints:
  GET  /patients               — List all patients with latest risk per disease (Phase 6)
  POST /patient/register       — Register a new patient
  GET  /patient/{id}/history   — Get prediction history + risk trend
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.database import get_db
from api.db_models import Patient, Prediction
from api.schemas import (
    PatientRegisterRequest,
    PatientRegisterResponse,
    PatientHistoryResponse,
    HistoryPrediction,
)

_TIER_ORDER = {"CRITICAL": 4, "HIGH": 3, "MODERATE": 2, "LOW": 1}

router = APIRouter(tags=["Patients"])


# ═══════════════════════════════════════════════════════════════════════════════
# GET /patients  (Phase 6 — React Patient Queue)
# ═══════════════════════════════════════════════════════════════════════════════

@router.get(
    "/patients",
    summary="List all patients with their latest prediction per disease",
)
def list_patients(
    ward: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    Returns all patients with their latest prediction per disease and
    an overall risk tier (highest severity across diseases).
    Sorted by overall_tier severity descending (CRITICAL first).
    """
    query = db.query(Patient).order_by(Patient.created_at.desc())
    if ward:
        query = query.filter(Patient.ward == ward)
    patients = query.all()

    result = []
    for p in patients:
        latest_preds = {}
        for disease in ["diabetes", "heart", "liver", "lung", "blood"]:
            pred = (
                db.query(Prediction)
                .filter(
                    Prediction.patient_id == p.patient_id,
                    Prediction.disease == disease,
                )
                .order_by(Prediction.predicted_at.desc())
                .first()
            )
            if pred:
                latest_preds[disease] = {
                    "prediction_id": pred.prediction_id,
                    "risk_score": pred.risk_score,
                    "risk_tier": pred.risk_tier,
                    "predicted_at": pred.predicted_at.isoformat(),
                }

        # Overall tier = highest severity across all predicted diseases
        overall_tier = "LOW"
        if latest_preds:
            tiers = [v["risk_tier"] for v in latest_preds.values()]
            overall_tier = max(tiers, key=lambda t: _TIER_ORDER.get(t, 0))

        result.append({
            "patient_id": p.patient_id,
            "hospital_id": p.hospital_id,
            "patient_name": p.patient_name or "Anonymous Patient",
            "age": p.age,
            "gender": p.gender,
            "status": p.status or "Pending",
            "medical_data": p.medical_data,
            "ward": p.ward,
            "admission_date": p.admission_date.isoformat() if p.admission_date else None,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "latest_predictions": latest_preds,
            "overall_tier": overall_tier,
        })

    # Sort by overall_tier severity descending
    result.sort(key=lambda x: _TIER_ORDER.get(x["overall_tier"], 0), reverse=True)
    return {"total": len(result), "patients": result}


# ═══════════════════════════════════════════════════════════════════════════════
# POST /patient/register
# ═══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/patient/register",
    response_model=PatientRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new hospital patient",
)
def register_patient(req: PatientRegisterRequest, db: Session = Depends(get_db)):
    """
    Insert a new patient record and return the generated UUID.
    """
    patient = Patient(
        hospital_id=req.hospital_id,
        patient_name=req.patient_name or "Anonymous Patient",
        age=req.age,
        gender=req.gender,
        status=req.status or "Pending",
        medical_data=req.medical_data,
        admission_date=req.admission_date,
        ward=req.ward,
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)

    return PatientRegisterResponse(
        patient_id=patient.patient_id,
        hospital_id=patient.hospital_id,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# GET /patient/{patient_id}/history
# ═══════════════════════════════════════════════════════════════════════════════

def _compute_risk_trend(predictions: list) -> str:
    """
    Analyse chronological risk scores to determine overall trend.
    Returns: IMPROVING / WORSENING / STABLE / INSUFFICIENT_DATA
    """
    if len(predictions) < 2:
        return "INSUFFICIENT_DATA"

    scores = [p.risk_score for p in predictions]
    # Simple linear trend: compare first half mean to second half mean
    mid = len(scores) // 2
    first_half = sum(scores[:mid]) / mid
    second_half = sum(scores[mid:]) / (len(scores) - mid)

    delta = second_half - first_half
    if delta < -0.05:
        return "IMPROVING"
    elif delta > 0.05:
        return "WORSENING"
    else:
        return "STABLE"


@router.get(
    "/patient/{patient_id}/history",
    response_model=PatientHistoryResponse,
    summary="Get all predictions for a patient with risk trend",
)
def get_patient_history(patient_id: str, db: Session = Depends(get_db)):
    """
    Query all predictions for a patient, ordered chronologically.
    Includes a risk_trend field indicating whether the patient is
    getting better, worse, or remaining stable.
    """
    # Verify patient exists
    patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found",
        )

    # Fetch predictions ordered by time
    preds = (
        db.query(Prediction)
        .filter(Prediction.patient_id == patient_id)
        .order_by(Prediction.predicted_at.asc())
        .all()
    )

    history = [
        HistoryPrediction(
            prediction_id=p.prediction_id,
            disease=p.disease,
            risk_score=p.risk_score,
            risk_tier=p.risk_tier,
            model_used=p.model_used,
            predicted_at=p.predicted_at,
        )
        for p in preds
    ]

    return PatientHistoryResponse(
        patient_id=patient_id,
        total_predictions=len(history),
        risk_trend=_compute_risk_trend(preds),
        predictions=history,
    )
