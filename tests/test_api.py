"""
test_api.py
MediSense AI — Phase 5: Comprehensive API Test Suite

Tests all 7+ endpoints using FastAPI TestClient with SQLite in-memory DB.
No Docker required for running tests.

Run: python -m pytest tests/test_api.py -v
"""

import os
import sys
import time
import uuid

import pytest
from fastapi.testclient import TestClient

# Ensure project root is on path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# ─── Override DATABASE_URL BEFORE importing the app ──────────────────────────
os.environ["DATABASE_URL"] = "sqlite:///./medisense_test.db"

from api.database import engine, Base
from api.main import app

client = TestClient(app)

# ─── Shared state across tests ──────────────────────────────────────────────
_patient_id: str = ""


# ═══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(scope="module", autouse=True)
def setup_database():
    """Create tables before the test module runs, drop after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    # Clean up test database file
    test_db = os.path.join(PROJECT_ROOT, "medisense_test.db")
    if os.path.exists(test_db):
        try:
            os.remove(test_db)
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 1: HEALTH CHECK
# ═══════════════════════════════════════════════════════════════════════════════

def test_health_check():
    """GET /health should return healthy status."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["service"] == "MediSense AI"
    assert data["version"] == "5.0.0"
    print(f"  [OK] Health check: {data}")


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 2: PATIENT REGISTRATION
# ═══════════════════════════════════════════════════════════════════════════════

def test_register_patient():
    """POST /patient/register should return a UUID patient_id."""
    global _patient_id

    payload = {
        "hospital_id": "HOSP-TEST-001",
        "age": 45,
        "gender": "Male",
        "admission_date": "2026-06-08T10:00:00",
        "ward": "General Medicine",
    }
    resp = client.post("/patient/register", json=payload)
    assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
    data = resp.json()

    assert "patient_id" in data
    assert data["hospital_id"] == "HOSP-TEST-001"
    assert data["message"] == "Patient registered successfully"

    # Validate UUID format
    _patient_id = data["patient_id"]
    uuid.UUID(_patient_id)  # raises ValueError if invalid
    print(f"  [OK] Patient registered: {_patient_id}")


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 3: DIABETES PREDICTION
# ═══════════════════════════════════════════════════════════════════════════════

def test_predict_diabetes():
    """POST /predict/diabetes should return risk_score in [0, 1]."""
    payload = {
        "patient_id": _patient_id,
        "Pregnancies": 2,
        "Glucose": 120,
        "BloodPressure": 70,
        "SkinThickness": 20,
        "Insulin": 80,
        "BMI": 25.0,
        "DiabetesPedigreeFunction": 0.3,
        "Age": 35,
    }
    resp = client.post("/predict/diabetes", json=payload)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()

    assert 0.0 <= data["risk_score"] <= 1.0
    assert data["disease"] == "diabetes"
    assert data["patient_id"] == _patient_id
    assert "prediction_id" in data
    assert data["risk_tier"] in ("LOW", "MODERATE", "HIGH", "CRITICAL")
    print(f"  [OK] Diabetes: score={data['risk_score']:.4f}, tier={data['risk_tier']}")


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 4: HEART PREDICTION
# ═══════════════════════════════════════════════════════════════════════════════

def test_predict_heart():
    """POST /predict/heart should return valid risk_tier."""
    payload = {
        "patient_id": _patient_id,
        "age": 50,
        "sex": 1,
        "cp": 0,
        "trestbps": 120,
        "chol": 200,
        "fbs": 0,
        "restecg": 0,
        "thalach": 150,
        "exang": 0,
        "oldpeak": 1.0,
        "slope": 1,
        "ca": 0,
        "thal": 2,
    }
    resp = client.post("/predict/heart", json=payload)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()

    assert data["risk_tier"] in ("LOW", "MODERATE", "HIGH", "CRITICAL")
    assert data["disease"] == "heart"
    assert len(data["top_features"]) >= 1
    print(f"  [OK] Heart: score={data['risk_score']:.4f}, tier={data['risk_tier']}")


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 5: LIVER PREDICTION
# ═══════════════════════════════════════════════════════════════════════════════

def test_predict_liver():
    """POST /predict/liver should return top_features with 3 items."""
    payload = {
        "patient_id": _patient_id,
        "Age": 40,
        "Gender": 1,
        "Total_Bilirubin": 1.0,
        "Direct_Bilirubin": 0.3,
        "Alkaline_Phosphotase": 200,
        "Alamine_Aminotransferase": 40,
        "Aspartate_Aminotransferase": 45,
        "Total_Protiens": 6.5,
        "Albumin": 3.5,
        "Albumin_and_Globulin_Ratio": 1.0,
    }
    resp = client.post("/predict/liver", json=payload)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()

    assert data["disease"] == "liver"
    assert len(data["top_features"]) == 3
    for feat in data["top_features"]:
        assert "feature" in feat
        assert "sentence" in feat
        assert feat["direction"] in ("increases", "decreases")
    print(f"  [OK] Liver: score={data['risk_score']:.4f}, features={len(data['top_features'])}")


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 6: PREDICT ALL (PARALLEL) — KEY TEST
# ═══════════════════════════════════════════════════════════════════════════════

def test_predict_all():
    """POST /predict/all should return 3 predictions."""
    payload = {
        "patient_id": _patient_id,
        "diabetes": {
            "patient_id": _patient_id,
            "Pregnancies": 2, "Glucose": 120, "BloodPressure": 70,
            "SkinThickness": 20, "Insulin": 80, "BMI": 25.0,
            "DiabetesPedigreeFunction": 0.3, "Age": 35,
        },
        "heart": {
            "patient_id": _patient_id,
            "age": 50, "sex": 1, "cp": 0, "trestbps": 120, "chol": 200,
            "fbs": 0, "restecg": 0, "thalach": 150, "exang": 0,
            "oldpeak": 1.0, "slope": 1, "ca": 0, "thal": 2,
        },
        "liver": {
            "patient_id": _patient_id,
            "Age": 40, "Gender": 1, "Total_Bilirubin": 1.0,
            "Direct_Bilirubin": 0.3, "Alkaline_Phosphotase": 200,
            "Alamine_Aminotransferase": 40, "Aspartate_Aminotransferase": 45,
            "Total_Protiens": 6.5, "Albumin": 3.5,
            "Albumin_and_Globulin_Ratio": 1.0,
        },
    }

    start = time.perf_counter()
    resp = client.post("/predict/all", json=payload)
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()

    assert len(data["predictions"]) == 3
    diseases_returned = {p["disease"] for p in data["predictions"]}
    assert diseases_returned == {"diabetes", "heart", "liver"}

    for pred in data["predictions"]:
        assert 0.0 <= pred["risk_score"] <= 1.0
        assert pred["risk_tier"] in ("LOW", "MODERATE", "HIGH", "CRITICAL")

    print(f"  [OK] All 3 predictions: {elapsed_ms:.0f}ms (server: {data['total_time_ms']:.0f}ms)")
    print(f"    Diabetes: {data['predictions'][0]['risk_score']:.4f}")
    print(f"    Heart:    {data['predictions'][1]['risk_score']:.4f}")
    print(f"    Liver:    {data['predictions'][2]['risk_score']:.4f}")


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 7: PATIENT HISTORY
# ═══════════════════════════════════════════════════════════════════════════════

def test_patient_history():
    """GET /patient/{id}/history should return all stored predictions."""
    resp = client.get(f"/patient/{_patient_id}/history")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()

    assert data["patient_id"] == _patient_id
    # We made 3 individual predictions + 3 from /predict/all = 6 total
    assert data["total_predictions"] >= 3
    assert data["risk_trend"] in ("IMPROVING", "WORSENING", "STABLE", "INSUFFICIENT_DATA")
    assert isinstance(data["predictions"], list)
    assert len(data["predictions"]) >= 3
    print(f"  [OK] History: {data['total_predictions']} predictions, trend={data['risk_trend']}")


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 8: MODEL PERFORMANCE
# ═══════════════════════════════════════════════════════════════════════════════

def test_model_performance():
    """GET /model/performance should return all 18 model metrics."""
    resp = client.get("/model/performance")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()

    assert data["total_models"] == 18
    assert len(data["results"]) == 18
    assert len(data["active_models"]) == 3  # one best per disease

    # Verify all 3 diseases present
    diseases = {r["disease"] for r in data["results"]}
    assert "diabetes" in diseases
    assert "heart" in diseases
    assert "liver" in diseases
    print(f"  [OK] Model performance: {data['total_models']} models, active={data['active_models']}")


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 9: INVALID PATIENT (404)
# ═══════════════════════════════════════════════════════════════════════════════

def test_predict_invalid_patient():
    """POST /predict/diabetes with unknown patient_id should return 404."""
    payload = {
        "patient_id": str(uuid.uuid4()),  # non-existent
        "Pregnancies": 2, "Glucose": 120, "BloodPressure": 70,
        "SkinThickness": 20, "Insulin": 80, "BMI": 25.0,
        "DiabetesPedigreeFunction": 0.3, "Age": 35,
    }
    resp = client.post("/predict/diabetes", json=payload)
    assert resp.status_code == 404
    print(f"  [OK] Invalid patient returns 404")


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 10: SWAGGER DOCS
# ═══════════════════════════════════════════════════════════════════════════════

def test_swagger_docs():
    """GET /docs should return 200 (Swagger UI)."""
    resp = client.get("/docs")
    assert resp.status_code == 200
    print(f"  [OK] Swagger UI accessible at /docs")


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-s"])
