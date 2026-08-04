"""
db_models.py
MediSense AI — Phase 5: SQLAlchemy ORM Models

Tables:
  patients     — Registered hospital patients
  lab_results  — Laboratory test results per patient
  predictions  — Disease risk predictions with SHAP data
  models       — ML model registry & performance metadata
  audit_log    — HIPAA-compliant API call audit trail
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime,
    ForeignKey, Text, JSON,
)
from sqlalchemy.orm import relationship

from api.database import Base


# ─── Helper ───────────────────────────────────────────────────────────────────
def _uuid() -> str:
    """Generate a new UUID4 string (used as default for PK columns)."""
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ═══════════════════════════════════════════════════════════════════════════════
# 1. PATIENTS
# ═══════════════════════════════════════════════════════════════════════════════

class Patient(Base):
    __tablename__ = "patients"

    patient_id     = Column(String(36), primary_key=True, default=_uuid)
    hospital_id    = Column(String(100), nullable=False, index=True)
    patient_name   = Column(String(200), nullable=True)
    age            = Column(Integer, nullable=False)
    gender         = Column(String(20), nullable=False)
    status         = Column(String(50), default="Pending")
    medical_data   = Column(Text, nullable=True)
    admission_date = Column(DateTime, nullable=True)
    ward           = Column(String(100), nullable=True)
    created_at     = Column(DateTime, default=_utcnow)

    # Relationships
    lab_results  = relationship("LabResult", back_populates="patient", cascade="all, delete-orphan")
    predictions  = relationship("Prediction", back_populates="patient", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Patient {self.patient_id} name={self.patient_name} hospital={self.hospital_id}>"


# ═══════════════════════════════════════════════════════════════════════════════
# 2. LAB RESULTS
# ═══════════════════════════════════════════════════════════════════════════════

class LabResult(Base):
    __tablename__ = "lab_results"

    result_id    = Column(String(36), primary_key=True, default=_uuid)
    patient_id   = Column(String(36), ForeignKey("patients.patient_id"), nullable=False, index=True)
    test_name    = Column(String(200), nullable=False)
    test_value   = Column(Float, nullable=False)
    unit         = Column(String(50), nullable=True)
    collected_at = Column(DateTime, nullable=True)

    # Relationship
    patient = relationship("Patient", back_populates="lab_results")

    def __repr__(self):
        return f"<LabResult {self.test_name}={self.test_value}>"


# ═══════════════════════════════════════════════════════════════════════════════
# 3. PREDICTIONS
# ═══════════════════════════════════════════════════════════════════════════════

class Prediction(Base):
    __tablename__ = "predictions"

    prediction_id  = Column(String(36), primary_key=True, default=_uuid)
    patient_id     = Column(String(36), ForeignKey("patients.patient_id"), nullable=False, index=True)
    disease        = Column(String(20), nullable=False)          # diabetes / heart / liver
    risk_score     = Column(Float, nullable=False)
    risk_tier      = Column(String(20), nullable=False)          # LOW / MODERATE / HIGH / CRITICAL
    model_used     = Column(String(100), nullable=True)
    model_version  = Column(String(50), nullable=True)
    shap_json      = Column(JSON, nullable=True)                 # top_features array
    true_outcome   = Column(Float, nullable=True)                # Doctor confirmed outcome (0.0 or 1.0)
    predicted_at   = Column(DateTime, default=_utcnow)

    # Relationship
    patient = relationship("Patient", back_populates="predictions")

    def __repr__(self):
        return f"<Prediction {self.disease} risk={self.risk_score:.2f} tier={self.risk_tier}>"


# ═══════════════════════════════════════════════════════════════════════════════
# 4. MODELS (Registry)
# ═══════════════════════════════════════════════════════════════════════════════

class ModelRecord(Base):
    __tablename__ = "models"

    model_id    = Column(String(36), primary_key=True, default=_uuid)
    disease     = Column(String(20), nullable=False)
    algorithm   = Column(String(100), nullable=False)
    auc_score   = Column(Float, nullable=True)
    f1_score    = Column(Float, nullable=True)
    version     = Column(String(50), default="1.0.0")
    is_active   = Column(Boolean, default=False)
    deployed_at = Column(DateTime, default=_utcnow)

    def __repr__(self):
        return f"<Model {self.disease}/{self.algorithm} active={self.is_active}>"


# ═══════════════════════════════════════════════════════════════════════════════
# 5. AUDIT LOG
# ═══════════════════════════════════════════════════════════════════════════════

class AuditLog(Base):
    __tablename__ = "audit_log"

    log_id               = Column(String(36), primary_key=True, default=_uuid)
    endpoint             = Column(String(500), nullable=False)
    patient_id           = Column(String(36), nullable=True)
    request_payload_hash = Column(String(64), nullable=True)     # SHA-256 hash
    response_status      = Column(Integer, nullable=True)
    response_time_ms     = Column(Float, nullable=True)
    called_at            = Column(DateTime, default=_utcnow)

    def __repr__(self):
        return f"<AuditLog {self.endpoint} status={self.response_status}>"


# ═══════════════════════════════════════════════════════════════════════════════
# 6. DRIFT ALERTS
# ═══════════════════════════════════════════════════════════════════════════════

class DriftAlert(Base):
    __tablename__ = "drift_alerts"

    alert_id     = Column(String(36), primary_key=True, default=_uuid)
    disease      = Column(String(20), nullable=False)
    baseline_auc = Column(Float, nullable=False)
    current_auc  = Column(Float, nullable=False)
    drift_pct    = Column(Float, nullable=False)
    message      = Column(Text, nullable=False)
    created_at   = Column(DateTime, default=_utcnow)

    def __repr__(self):
        return f"<DriftAlert {self.disease} drift={self.drift_pct:.2f}%>"


# ═══════════════════════════════════════════════════════════════════════════════
# 7. DYNAMIC DOCTORS
# ═══════════════════════════════════════════════════════════════════════════════

class Doctor(Base):
    __tablename__ = "doctors"

    doctor_id     = Column(String(36), primary_key=True, default=_uuid)
    name          = Column(String(200), nullable=False)
    avatar        = Column(String(200), nullable=True)  # Preset key or URL
    specialty     = Column(String(200), nullable=False)
    experience    = Column(Integer, nullable=False)     # in years
    qualification = Column(String(200), nullable=False)
    affiliation   = Column(String(200), nullable=False)
    contact       = Column(String(200), nullable=True)
    created_at    = Column(DateTime, default=_utcnow)

    # Relationship
    reviews = relationship("DoctorReview", back_populates="doctor", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Doctor {self.name} specialty={self.specialty}>"


class DoctorReview(Base):
    __tablename__ = "doctor_reviews"

    review_id  = Column(String(36), primary_key=True, default=_uuid)
    doctor_id  = Column(String(36), ForeignKey("doctors.doctor_id"), nullable=False, index=True)
    rating     = Column(Integer, nullable=False)  # 1 to 5 stars
    review     = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    # Relationship
    doctor = relationship("Doctor", back_populates="reviews")

    def __repr__(self):
        return f"<DoctorReview doctor={self.doctor_id} rating={self.rating}>"


