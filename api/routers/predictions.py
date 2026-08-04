"""
predictions.py
MediSense AI — Phase 5: Prediction Router

Endpoints:
  POST /predict/diabetes   — Single diabetes prediction
  POST /predict/heart      — Single heart disease prediction
  POST /predict/liver      — Single liver disease prediction
  POST /predict/all        — Parallel all-disease prediction (key endpoint)
"""

import sys
import os
import time
import uuid
import threading
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

# Ensure project root is on sys.path for utils imports
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from api.database import get_db, SessionLocal
from api.db_models import Patient, Prediction
from api.schemas import (
    DiabetesPredictRequest,
    HeartPredictRequest,
    LiverPredictRequest,
    LungPredictRequest,
    BloodPredictRequest,
    AllDiseasesRequest,
    PredictionResponse,
    AllPredictionResponse,
    TopFeature,
)

# ─── Import the existing prediction engine from Phase 3 ──────────────────────
from utils.explain import explain_prediction

router = APIRouter(tags=["Predictions"])


# ═══════════════════════════════════════════════════════════════════════════════
# HELPER: Run prediction, store in DB, return response
# ═══════════════════════════════════════════════════════════════════════════════

def _extract_features(req, disease: str) -> dict:
    """
    Extract the feature dict from a disease-specific request,
    excluding patient_id which is not a model feature.
    """
    data = req.model_dump() if hasattr(req, "model_dump") else req.dict()
    data.pop("patient_id", None)
    return data


def _run_single_prediction(
    disease: str,
    features: dict,
    patient_id: str,
    db: Session,
) -> PredictionResponse:
    """
    Core prediction logic shared by all endpoints:
    1. Call explain_prediction() from utils/explain.py
    2. Store result in predictions table
    3. Return PredictionResponse
    """
    # Verify patient exists
    patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found. Register first via POST /patient/register",
        )

    # Run prediction + SHAP explanation
    result = explain_prediction(features, disease)

    # Build top_features list
    top_features = [
        TopFeature(
            feature=f["feature"],
            value=f["value"],
            unit=f.get("unit", ""),
            shap_value=f["shap_value"],
            direction=f["direction"],
            sentence=f["sentence"],
        )
        for f in result["top_features"]
    ]

    # Persist to database
    now = datetime.now(timezone.utc)
    pred = Prediction(
        prediction_id=str(uuid.uuid4()),
        patient_id=patient_id,
        disease=disease,
        risk_score=result["risk_score"],
        risk_tier=result["risk_tier"],
        model_used="Random_Forest",
        model_version="1.0.0",
        shap_json=[f.model_dump() if hasattr(f, "model_dump") else f.dict() for f in top_features],
        predicted_at=now,
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)

    return PredictionResponse(
        prediction_id=pred.prediction_id,
        patient_id=patient_id,
        disease=disease,
        risk_score=result["risk_score"],
        risk_tier=result["risk_tier"],
        top_features=top_features,
        model_used="Random_Forest",
        predicted_at=now,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# POST /predict/diabetes
# ═══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/predict/diabetes",
    response_model=PredictionResponse,
    summary="Predict diabetes risk for a registered patient",
)
def predict_diabetes(req: DiabetesPredictRequest, db: Session = Depends(get_db)):
    features = _extract_features(req, "diabetes")
    return _run_single_prediction("diabetes", features, req.patient_id, db)


# ═══════════════════════════════════════════════════════════════════════════════
# POST /predict/heart
# ═══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/predict/heart",
    response_model=PredictionResponse,
    summary="Predict heart disease risk for a registered patient",
)
def predict_heart(req: HeartPredictRequest, db: Session = Depends(get_db)):
    features = _extract_features(req, "heart")
    return _run_single_prediction("heart", features, req.patient_id, db)


# ═══════════════════════════════════════════════════════════════════════════════
# POST /predict/liver
# ═══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/predict/liver",
    response_model=PredictionResponse,
    summary="Predict liver disease risk for a registered patient",
)
def predict_liver(req: LiverPredictRequest, db: Session = Depends(get_db)):
    features = _extract_features(req, "liver")
    return _run_single_prediction("liver", features, req.patient_id, db)


# ═══════════════════════════════════════════════════════════════════════════════
# POST /predict/all  ← KEY ENDPOINT (parallel 3-disease prediction)
# ═══════════════════════════════════════════════════════════════════════════════

# Threading lock to serialize SHAP computations (explain_prediction
# monkey-patches model.estimators_ which is not thread-safe)
_prediction_lock = threading.Lock()


def _predict_single_for_thread(disease: str, features: dict, patient_id: str) -> PredictionResponse:
    """
    Thread-safe wrapper: each thread gets its own DB session
    and acquires the prediction lock for SHAP computation safety.
    """
    db = SessionLocal()
    try:
        with _prediction_lock:
            return _run_single_prediction(disease, features, patient_id, db)
    finally:
        db.close()


@router.post(
    "/predict/all",
    response_model=AllPredictionResponse,
    summary="Run all 3 disease predictions in parallel (<500ms target)",
)
def predict_all_diseases(req: AllDiseasesRequest, db: Session = Depends(get_db)):
    """
    Accepts feature sets for all 3 diseases and runs predictions
    concurrently using ThreadPoolExecutor.
    Target response time: <500ms.
    """
    patient_id = req.patient_id

    # Verify patient exists before spawning threads
    patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found. Register first via POST /patient/register",
        )

    start = time.perf_counter()

    # Build task list
    tasks = {
        "diabetes": _extract_features(req.diabetes, "diabetes"),
        "heart":    _extract_features(req.heart, "heart"),
        "liver":    _extract_features(req.liver, "liver"),
    }
    if req.lung:
        tasks["lung"] = _extract_features(req.lung, "lung")
    if req.blood:
        tasks["blood"] = _extract_features(req.blood, "blood")

    results: list[PredictionResponse] = []
    errors: list[str] = []

    # Run all predictions in parallel (up to 5 workers)
    max_workers = len(tasks)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_disease = {
            executor.submit(
                _predict_single_for_thread, disease, features, patient_id
            ): disease
            for disease, features in tasks.items()
        }

        for future in future_to_disease:
            disease = future_to_disease[future]
            try:
                pred_response = future.result()
                results.append(pred_response)
            except Exception as e:
                errors.append(f"{disease}: {str(e)}")

    elapsed_ms = (time.perf_counter() - start) * 1000

    if errors:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction errors: {'; '.join(errors)}",
        )

    # Sort results by disease name for deterministic order
    results.sort(key=lambda r: r.disease)

    return AllPredictionResponse(
        patient_id=patient_id,
        predictions=results,
        total_time_ms=round(elapsed_ms, 2),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# POST /predict/lung
# ═══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/predict/lung",
    response_model=PredictionResponse,
    summary="Predict lung disease risk for a registered patient",
)
def predict_lung(req: LungPredictRequest, db: Session = Depends(get_db)):
    features = _extract_features(req, "lung")
    return _run_single_prediction("lung", features, req.patient_id, db)


# ═══════════════════════════════════════════════════════════════════════════════
# POST /predict/blood
# ═══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/predict/blood",
    response_model=PredictionResponse,
    summary="Predict blood disease risk for a registered patient",
)
def predict_blood(req: BloodPredictRequest, db: Session = Depends(get_db)):
    features = _extract_features(req, "blood")
    return _run_single_prediction("blood", features, req.patient_id, db)
