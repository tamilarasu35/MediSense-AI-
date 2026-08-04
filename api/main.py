"""
main.py
MediSense AI — Phase 5: FastAPI Application Entry Point

Production-ready API with:
  - CORS middleware for cross-origin requests
  - Automatic audit logging middleware (HIPAA-compliant)
  - Health check endpoint
  - Swagger UI at /docs
  - 3 routers: patients, predictions, models
"""

import hashlib
import time
import uuid
import sys
import os
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

# Ensure project root is on sys.path
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from api.database import create_tables, SessionLocal
from api.db_models import AuditLog, ModelRecord, Patient, Prediction, Doctor, DoctorReview
from api.schemas import HealthResponse
from api.routers import patients, predictions, models, analytics, alerts, doctors

import pandas as pd


# ═══════════════════════════════════════════════════════════════════════════════
# APP INITIALISATION
# ═══════════════════════════════════════════════════════════════════════════════

app = FastAPI(
    title="MediSense AI — Clinical Decision Support API",
    description=(
        "Real-time multi-disease prediction pipeline for hospital clinical "
        "decision support. Predicts diabetes, heart disease, and liver disease "
        "risk with SHAP-powered explainability."
    ),
    version="5.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


# ═══════════════════════════════════════════════════════════════════════════════
# MIDDLEWARE: CORS
# ═══════════════════════════════════════════════════════════════════════════════

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Open for dev; restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

static_dir = os.path.join(_PROJECT_ROOT, "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/", include_in_schema=False)
def serve_index():
    index_path = os.path.join(_PROJECT_ROOT, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "MediSense AI API Running. Visit /docs for API Documentation."}


@app.get("/portal", include_in_schema=False)
def serve_portal():
    portal_path = os.path.join(_PROJECT_ROOT, "portal.html")
    if os.path.exists(portal_path):
        return FileResponse(portal_path)
    index_path = os.path.join(_PROJECT_ROOT, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "MediSense AI portal page not found."}



# ═══════════════════════════════════════════════════════════════════════════════
# MIDDLEWARE: AUDIT LOGGING
# ═══════════════════════════════════════════════════════════════════════════════

class AuditLoggingMiddleware(BaseHTTPMiddleware):
    """
    Logs every API request to the audit_log table.
    - Hashes request body with SHA-256 (never stores raw PHI)
    - Records endpoint, response status, response time in ms
    """

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()

        # Read body and hash it (don't store raw payload for HIPAA compliance)
        body_bytes = await request.body()
        payload_hash = hashlib.sha256(body_bytes).hexdigest() if body_bytes else None

        # Process request
        response = await call_next(request)

        elapsed_ms = (time.perf_counter() - start) * 1000

        # Write audit log (skip for /docs, /openapi.json, /redoc, /favicon)
        endpoint = request.url.path
        skip_paths = {"/docs", "/openapi.json", "/redoc", "/favicon.ico"}
        if endpoint not in skip_paths:
            try:
                db = SessionLocal()
                audit = AuditLog(
                    log_id=str(uuid.uuid4()),
                    endpoint=endpoint,
                    patient_id=None,  # extracted from body if needed
                    request_payload_hash=payload_hash,
                    response_status=response.status_code,
                    response_time_ms=round(elapsed_ms, 2),
                    called_at=datetime.now(timezone.utc),
                )
                db.add(audit)
                db.commit()
                db.close()
            except Exception:
                pass  # Audit logging should never crash the API

        return response


app.add_middleware(AuditLoggingMiddleware)


# ═══════════════════════════════════════════════════════════════════════════════
# ROUTERS
# ═══════════════════════════════════════════════════════════════════════════════

app.include_router(patients.router)
app.include_router(predictions.router)
app.include_router(models.router)
app.include_router(analytics.router)
app.include_router(alerts.router)
app.include_router(doctors.router)


# ═══════════════════════════════════════════════════════════════════════════════
# STARTUP EVENT
# ═══════════════════════════════════════════════════════════════════════════════

@app.on_event("startup")
def on_startup():
    """Create tables and seed model metadata from benchmark_results.csv."""
    print("[STARTUP] Creating database tables …")
    create_tables()

    db = SessionLocal()
    try:
        # Seed model registry from benchmark_results.csv if table is empty
        benchmark_path = os.path.join(_PROJECT_ROOT, "benchmark_results.csv")
        if os.path.exists(benchmark_path):
            existing = db.query(ModelRecord).count()
            if existing == 0:
                print("[STARTUP] Seeding model registry from benchmark_results.csv …")
                df = pd.read_csv(benchmark_path)
                for _, row in df.iterrows():
                    record = ModelRecord(
                        model_id=str(uuid.uuid4()),
                        disease=row["Disease"],
                        algorithm=row["Algorithm"],
                        auc_score=float(row["AUC_ROC"]),
                        f1_score=float(row["F1"]),
                        version="1.0.0",
                        is_active=bool(row["is_best"]),
                        deployed_at=datetime.now(timezone.utc),
                    )
                    db.add(record)
                db.commit()
                print(f"[STARTUP] Seeded {len(df)} model records.")
            else:
                print(f"[STARTUP] Model registry already has {existing} records.")

        # Seed doctors if empty
        existing_docs = db.query(Doctor).count()
        if existing_docs == 0:
            print("[STARTUP] Seeding default doctors …")
            default_docs = [
                {
                    "name": "Dr. Sarah Jenkins",
                    "specialty": "Cardiology",
                    "experience": 14,
                    "qualification": "MD, FACC",
                    "affiliation": "Metro Medical Center",
                    "contact": "sarah.jenkins@medisense.ai",
                    "avatar": "doctor_female_cardiology"
                },
                {
                    "name": "Dr. Marcus Vance",
                    "specialty": "Neurology / Hematology",
                    "experience": 18,
                    "qualification": "MD, PhD",
                    "affiliation": "Metro Medical Center",
                    "contact": "marcus.vance@medisense.ai",
                    "avatar": "doctor_male_neurology"
                },
                {
                    "name": "Dr. Emily Ross",
                    "specialty": "Pulmonology / Internal Medicine",
                    "experience": 8,
                    "qualification": "MD",
                    "affiliation": "St. Jude Clinic",
                    "contact": "emily.ross@medisense.ai",
                    "avatar": "doctor_female_pulmonology"
                },
                {
                    "name": "Dr. Albert Chen",
                    "specialty": "Hepatology / Gastroenterology",
                    "experience": 12,
                    "qualification": "MBBS, MD",
                    "affiliation": "City Health Hospital",
                    "contact": "albert.chen@medisense.ai",
                    "avatar": "doctor_male_hepatology"
                }
            ]
            for d_info in default_docs:
                doc = Doctor(
                    doctor_id=str(uuid.uuid4()),
                    name=d_info["name"],
                    avatar=d_info["avatar"],
                    specialty=d_info["specialty"],
                    experience=d_info["experience"],
                    qualification=d_info["qualification"],
                    affiliation=d_info["affiliation"],
                    contact=d_info["contact"],
                    created_at=datetime.now(timezone.utc)
                )
                db.add(doc)
            db.commit()
            print("[STARTUP] Seeded 4 default doctors.")

            # Seed default reviews
            all_docs = db.query(Doctor).all()
            for doc in all_docs:
                review1 = DoctorReview(
                    review_id=str(uuid.uuid4()),
                    doctor_id=doc.doctor_id,
                    rating=5 if "Sarah" in doc.name or "Marcus" in doc.name else 4,
                    review="Highly professional, very thorough in diagnosing and explaining predictions.",
                    created_at=datetime.now(timezone.utc)
                )
                review2 = DoctorReview(
                    review_id=str(uuid.uuid4()),
                    doctor_id=doc.doctor_id,
                    rating=4,
                    review="Excellent physician. Clear instructions and friendly demeanor.",
                    created_at=datetime.now(timezone.utc)
                )
                db.add(review1)
                db.add(review2)
            db.commit()
            print("[STARTUP] Seeded default reviews.")

        # Seed default patients if empty
        existing_pats = db.query(Patient).count()
        if existing_pats == 0:
            print("[STARTUP] Seeding default patients …")
            p1_id = str(uuid.uuid4())
            p1 = Patient(
                patient_id=p1_id,
                hospital_id="HP002",
                patient_name="Alex Mercer",
                age=45,
                gender="Male",
                status="Completed",
                medical_data='{"clinical_notes": "Patient presents with mild chest discomfort and fatigue. Elevated blood pressure observed.", "vitals": {"blood_pressure": "138/88", "heart_rate": 82, "temperature": 98.6}}',
                admission_date=datetime.now(timezone.utc),
                ward="Cardiology A",
                created_at=datetime.now(timezone.utc)
            )
            db.add(p1)
            
            p2_id = str(uuid.uuid4())
            p2 = Patient(
                patient_id=p2_id,
                hospital_id="HP002",
                patient_name="Sophia Loren",
                age=62,
                gender="Female",
                status="Pending",
                medical_data='{"clinical_notes": "Follow-up for chronic cough and shortness of breath.", "vitals": {"blood_pressure": "120/80", "heart_rate": 75, "temperature": 99.1}}',
                admission_date=datetime.now(timezone.utc),
                ward="Pulmonary Unit",
                created_at=datetime.now(timezone.utc)
            )
            db.add(p2)
            db.commit()
            print("[STARTUP] Seeded default patients.")

    finally:
        db.close()

    print("[STARTUP] MediSense AI API ready! [OK]")


# ═══════════════════════════════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════════════════════════════

@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check / uptime monitor",
    tags=["System"],
)
def health_check():
    """Returns service status for uptime monitoring."""
    # Quick DB connectivity check
    db_status = "connected"
    try:
        from sqlalchemy import text
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
    except Exception:
        db_status = "error"

    return HealthResponse(
        status="healthy",
        service="MediSense AI",
        version="5.0.0",
        database=db_status,
    )
