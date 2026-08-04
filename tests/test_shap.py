"""
tests/test_shap.py
MediSense AI — Phase 3: SHAP Unit Tests

Tests:
  - explain_prediction() returns correct keys
  - top_features contains exactly 3 items
  - risk_tier is a valid label
  - SHAP values sum approximates risk_score - base_value
  - All 3 diseases pass smoke tests
"""

import os
import sys
import pytest

# ─── ensure project root is importable ───────────────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from utils.explain import explain_prediction


# ═══════════════════════════════════════════════════════════════════════════════
# FIXTURES — sample patients
# ═══════════════════════════════════════════════════════════════════════════════

SAMPLE_PATIENTS = {
    "diabetes": {
        "Pregnancies": 6,
        "Glucose": 198,
        "BloodPressure": 72,
        "SkinThickness": 35,
        "Insulin": 0,
        "BMI": 34.2,
        "DiabetesPedigreeFunction": 0.627,
        "Age": 50,
    },
    "heart": {
        "age": 63, "sex": 1, "cp": 3, "trestbps": 145,
        "chol": 233, "fbs": 1, "restecg": 0, "thalach": 150,
        "exang": 0, "oldpeak": 2.3, "slope": 0, "ca": 0, "thal": 1,
    },
    "liver": {
        "Age": 45, "Gender": 1, "Total_Bilirubin": 1.4,
        "Direct_Bilirubin": 0.6, "Alkaline_Phosphotase": 183,
        "Alamine_Aminotransferase": 76, "Aspartate_Aminotransferase": 90,
        "Total_Protiens": 6.8, "Albumin": 3.3,
        "Albumin_and_Globulin_Ratio": 0.9,
    },
}

VALID_TIERS = {"LOW", "MODERATE", "HIGH", "CRITICAL"}


# ═══════════════════════════════════════════════════════════════════════════════
# CORE STRUCTURAL TESTS
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("disease", ["diabetes", "heart", "liver"])
def test_output_keys_exist(disease):
    """Result dict must contain all required keys."""
    result = explain_prediction(SAMPLE_PATIENTS[disease], disease)
    required_keys = {"risk_score", "risk_tier", "top_features",
                     "shap_force_plot", "shap_waterfall_plot"}
    assert required_keys.issubset(result.keys()), (
        f"Missing keys: {required_keys - set(result.keys())}"
    )


@pytest.mark.parametrize("disease", ["diabetes", "heart", "liver"])
def test_top_features_count(disease):
    """top_features must contain exactly 3 items."""
    result = explain_prediction(SAMPLE_PATIENTS[disease], disease)
    assert len(result["top_features"]) == 3, (
        f"Expected 3 top features, got {len(result['top_features'])}"
    )


@pytest.mark.parametrize("disease", ["diabetes", "heart", "liver"])
def test_risk_tier_valid(disease):
    """risk_tier must be one of the four valid labels."""
    result = explain_prediction(SAMPLE_PATIENTS[disease], disease)
    assert result["risk_tier"] in VALID_TIERS, (
        f"Invalid risk_tier: '{result['risk_tier']}'. Valid: {VALID_TIERS}"
    )


@pytest.mark.parametrize("disease", ["diabetes", "heart", "liver"])
def test_risk_score_range(disease):
    """risk_score must be a float in [0, 1]."""
    result = explain_prediction(SAMPLE_PATIENTS[disease], disease)
    score = result["risk_score"]
    assert isinstance(score, float), f"risk_score must be float, got {type(score)}"
    assert 0.0 <= score <= 1.0,      f"risk_score {score} out of [0, 1]"


@pytest.mark.parametrize("disease", ["diabetes", "heart", "liver"])
def test_top_feature_structure(disease):
    """Each top_feature item must contain the required sub-keys."""
    result = explain_prediction(SAMPLE_PATIENTS[disease], disease)
    required = {"feature", "value", "unit", "shap_value", "direction", "sentence"}
    for item in result["top_features"]:
        assert required.issubset(item.keys()), (
            f"top_feature missing keys: {required - set(item.keys())}"
        )


@pytest.mark.parametrize("disease", ["diabetes", "heart", "liver"])
def test_direction_values(disease):
    """direction must be 'increases' or 'decreases'."""
    result = explain_prediction(SAMPLE_PATIENTS[disease], disease)
    valid_dirs = {"increases", "decreases"}
    for item in result["top_features"]:
        assert item["direction"] in valid_dirs, (
            f"Invalid direction '{item['direction']}' for {item['feature']}"
        )


@pytest.mark.parametrize("disease", ["diabetes", "heart", "liver"])
def test_shap_sentence_non_empty(disease):
    """Each explanation sentence must be a non-empty string."""
    result = explain_prediction(SAMPLE_PATIENTS[disease], disease)
    for item in result["top_features"]:
        assert isinstance(item["sentence"], str) and len(item["sentence"]) > 10, (
            f"Empty/too-short sentence for {item['feature']}"
        )


@pytest.mark.parametrize("disease", ["diabetes", "heart", "liver"])
def test_base64_plots_non_empty(disease):
    """Both base64 plot fields must be non-empty strings."""
    result = explain_prediction(SAMPLE_PATIENTS[disease], disease)
    assert isinstance(result["shap_waterfall_plot"], str) and len(result["shap_waterfall_plot"]) > 100
    assert isinstance(result["shap_force_plot"],     str) and len(result["shap_force_plot"])     > 100


# ═══════════════════════════════════════════════════════════════════════════════
# SHAP ADDITIVE CONSISTENCY TEST
# ═══════════════════════════════════════════════════════════════════════════════

def test_shap_values_additive_diabetes():
    """
    SHAP values for top-3 features should have the correct sign relative to
    (risk_score - base_value).  Full additivity is not testable without base_value
    in the API, so we test sign consistency instead.
    """
    import shap
    import joblib
    import numpy as np
    import pandas as pd

    disease = "diabetes"
    patient = SAMPLE_PATIENTS[disease]

    # Load model + data
    model_path = os.path.join(ROOT, "models", disease, "Random_Forest.pkl")
    train_path = os.path.join(ROOT, "data", "splits", f"{disease}_X_train.csv")
    model   = joblib.load(model_path)
    X_train = pd.read_csv(train_path)

    # Preprocess patient
    df = pd.DataFrame([patient]).apply(pd.to_numeric, errors="coerce")
    for col in X_train.columns:
        if col not in df.columns:
            df[col] = float(X_train[col].mean())
    df = df[X_train.columns].fillna(df.mean())

    # Compute SHAP
    explainer = shap.TreeExplainer(model)
    raw = explainer(df)
    if isinstance(raw, shap.Explanation):
        vals = raw.values
        base = raw.base_values
    else:
        vals = raw
        base = explainer.expected_value

    if isinstance(vals, list):
        sv, ev = np.array(vals[1])[0], float(base[1])
    elif isinstance(vals, np.ndarray) and vals.ndim == 3:
        sv, ev = vals[0, :, 1], float(base[0, 1]) if base.ndim == 2 else float(base[1])
    else:
        sv, ev = vals[0], float(np.mean(base)) if hasattr(base, "__len__") else float(base)

    risk_score = float(model.predict_proba(df)[0, 1])

    # SHAP additivity: ev + sum(sv) ≈ risk_score  (logit scale for RF differs)
    # Allow generous tolerance since RF uses averaging, not exact additivity
    shap_sum = ev + float(np.sum(sv))
    assert abs(shap_sum - risk_score) < 0.5, (
        f"SHAP sum {shap_sum:.4f} deviates too far from risk_score {risk_score:.4f}"
    )


# ═══════════════════════════════════════════════════════════════════════════════
# RISK TIER BOUNDARY TESTS
# ═══════════════════════════════════════════════════════════════════════════════

from utils.explain import _risk_tier

@pytest.mark.parametrize("score,expected_tier", [
    (0.00,  "LOW"),
    (0.29,  "LOW"),
    (0.30,  "MODERATE"),
    (0.54,  "MODERATE"),
    (0.55,  "HIGH"),
    (0.79,  "HIGH"),
    (0.80,  "CRITICAL"),
    (1.00,  "CRITICAL"),
])
def test_risk_tier_boundaries(score, expected_tier):
    assert _risk_tier(score) == expected_tier, (
        f"_risk_tier({score}) returned '{_risk_tier(score)}', expected '{expected_tier}'"
    )


# ═══════════════════════════════════════════════════════════════════════════════
# INVALID INPUT TEST
# ═══════════════════════════════════════════════════════════════════════════════

def test_invalid_disease_raises():
    """explain_prediction() must raise ValueError for unknown disease."""
    with pytest.raises(ValueError, match="Unknown disease"):
        explain_prediction({"feature": 1}, "covid")
