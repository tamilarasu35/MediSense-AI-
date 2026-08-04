"""
schemas.py
MediSense AI — Phase 5: Pydantic Request / Response Schemas

All request bodies validated here; response models serialized here.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# ═══════════════════════════════════════════════════════════════════════════════
# PATIENT
# ═══════════════════════════════════════════════════════════════════════════════

class PatientRegisterRequest(BaseModel):
    hospital_id: str = Field(..., description="Anonymised hospital patient number")
    patient_name: Optional[str] = None
    age: int = Field(..., ge=0, le=120)
    gender: str = Field(..., description="Male / Female / Other")
    status: Optional[str] = "Pending"
    medical_data: Optional[str] = None
    admission_date: Optional[datetime] = None
    ward: Optional[str] = None


class PatientRegisterResponse(BaseModel):
    patient_id: str
    hospital_id: str
    message: str = "Patient registered successfully"


# ═══════════════════════════════════════════════════════════════════════════════
# DISEASE PREDICTION REQUESTS
# ═══════════════════════════════════════════════════════════════════════════════

class DiabetesPredictRequest(BaseModel):
    patient_id: str
    Pregnancies: float
    Glucose: float
    BloodPressure: float
    SkinThickness: float
    Insulin: float
    BMI: float
    DiabetesPedigreeFunction: float
    Age: float


class HeartPredictRequest(BaseModel):
    patient_id: str
    age: float
    sex: float
    cp: float
    trestbps: float
    chol: float
    fbs: float
    restecg: float
    thalach: float
    exang: float
    oldpeak: float
    slope: float
    ca: float
    thal: float


class LiverPredictRequest(BaseModel):
    patient_id: str
    Age: float
    Gender: float = Field(..., description="0=Female, 1=Male (pre-encoded)")
    Total_Bilirubin: float
    Direct_Bilirubin: float
    Alkaline_Phosphotase: float
    Alamine_Aminotransferase: float
    Aspartate_Aminotransferase: float
    Total_Protiens: float
    Albumin: float
    Albumin_and_Globulin_Ratio: float


class LungPredictRequest(BaseModel):
    patient_id: str
    Smoking_Pack_Years: float
    Cough_Severity: float
    Shortness_of_Breath: float
    FVC: float
    FEV1: float
    Oxygen_Saturation: float
    Age: float


class BloodPredictRequest(BaseModel):
    patient_id: str
    Hemoglobin: float
    White_Blood_Cell_Count: float
    Platelet_Count: float
    Red_Blood_Cell_Count: float
    Age: float


class AllDiseasesRequest(BaseModel):
    patient_id: str
    diabetes: DiabetesPredictRequest
    heart: HeartPredictRequest
    liver: LiverPredictRequest
    lung: Optional[LungPredictRequest] = None
    blood: Optional[BloodPredictRequest] = None


# ═══════════════════════════════════════════════════════════════════════════════
# PREDICTION RESPONSES
# ═══════════════════════════════════════════════════════════════════════════════

class TopFeature(BaseModel):
    feature: str
    value: float
    unit: str
    shap_value: float
    direction: str
    sentence: str


class PredictionResponse(BaseModel):
    prediction_id: str
    patient_id: str
    disease: str
    risk_score: float
    risk_tier: str
    top_features: List[TopFeature]
    model_used: str
    predicted_at: datetime


class AllPredictionResponse(BaseModel):
    patient_id: str
    predictions: List[PredictionResponse]
    total_time_ms: float


# ═══════════════════════════════════════════════════════════════════════════════
# PATIENT HISTORY
# ═══════════════════════════════════════════════════════════════════════════════

class HistoryPrediction(BaseModel):
    prediction_id: str
    disease: str
    risk_score: float
    risk_tier: str
    model_used: Optional[str] = None
    predicted_at: datetime


class PatientHistoryResponse(BaseModel):
    patient_id: str
    total_predictions: int
    risk_trend: str  # "IMPROVING" / "WORSENING" / "STABLE" / "INSUFFICIENT_DATA"
    predictions: List[HistoryPrediction]


# ═══════════════════════════════════════════════════════════════════════════════
# MODEL PERFORMANCE
# ═══════════════════════════════════════════════════════════════════════════════

class ModelMetric(BaseModel):
    disease: str
    algorithm: str
    accuracy: float
    auc_roc: float
    precision: float
    recall: float
    f1: float
    mcc: float
    cv_auc_mean: float
    cv_auc_std: float
    is_best: bool


class ModelPerformanceResponse(BaseModel):
    total_models: int
    active_models: List[str]
    results: List[ModelMetric]


# ═══════════════════════════════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════════════════════════════

class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "MediSense AI"
    version: str = "5.0.0"
    database: str = "connected"


# ═══════════════════════════════════════════════════════════════════════════════
# DRIFT ALERTS & OUTCOMES (PHASE 7)
# ═══════════════════════════════════════════════════════════════════════════════

class DriftAlertCreateRequest(BaseModel):
    disease: str
    baseline_auc: float
    current_auc: float
    drift_pct: float
    message: str


class DriftAlertResponse(BaseModel):
    alert_id: str
    disease: str
    baseline_auc: float
    current_auc: float
    drift_pct: float
    message: str
    created_at: datetime


class OutcomeUpdateRequest(BaseModel):
    true_outcome: float = Field(..., description="0.0 for negative/normal, 1.0 for positive/diseased")

