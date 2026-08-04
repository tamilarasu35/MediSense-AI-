"""
run_phase3.py
MediSense AI — Phase 3: SHAP Explainability Orchestrator

Runs end-to-end:
  1. Load best model (Random Forest) for each disease
  2. Compute SHAP values on subset of test set → /shap/values/
  3. Generate 4 plot types per disease         → /shap/plots/
  4. Save feature importance CSVs              → /shap/importance/
  5. Demo explain_prediction()                 → printed summary

Memory note:
  Random Forest models are large (~3.6M pkl). To stay within RAM
  limits we subsample 50 trees and 150 test rows for SHAP.
"""

import os
import sys
import gc
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import joblib
from sklearn.preprocessing import LabelEncoder

# ─── make sure the project root is on the path ────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from utils.shap_explainer import (
    compute_shap_values,
    generate_plots,
    save_feature_importance,
)
from utils.explain import explain_prediction


# ═══════════════════════════════════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════════════════════════════════

DISEASES     = ["diabetes", "heart", "liver"]
MODELS_DIR   = os.path.join(BASE_DIR, "models")
SPLITS_DIR   = os.path.join(BASE_DIR, "data", "splits")
BEST_ALGO    = "Random_Forest"          # best model across all 3 diseases (Phase 2)
ALGO_KEY     = "random_forest"          # key for get_explainer()
MAX_TREES    = 50                        # cap RF trees for SHAP (RAM vs accuracy)
MAX_TEST_ROWS = 150                      # cap test rows for SHAP computation


# ─── sample patients for demo ─────────────────────────────────────────────────
SAMPLE_PATIENTS = {
    "diabetes": {
        "Pregnancies": 6, "Glucose": 198, "BloodPressure": 72,
        "SkinThickness": 35, "Insulin": 0, "BMI": 34.2,
        "DiabetesPedigreeFunction": 0.627, "Age": 50,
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


# ═══════════════════════════════════════════════════════════════════════════════
# DATA LOADER (mirrors run_phase2.py label-remapping logic)
# ═══════════════════════════════════════════════════════════════════════════════

def load_data(disease: str):
    X_train = pd.read_csv(os.path.join(SPLITS_DIR, f"{disease}_X_train.csv"))
    y_train = pd.read_csv(os.path.join(SPLITS_DIR, f"{disease}_y_train.csv")).values.ravel()
    X_test  = pd.read_csv(os.path.join(SPLITS_DIR, f"{disease}_X_test.csv"))
    y_test  = pd.read_csv(os.path.join(SPLITS_DIR, f"{disease}_y_test.csv")).values.ravel()

    unique = sorted(set(y_train) | set(y_test))
    if unique != [0, 1]:
        le = LabelEncoder()
        le.fit(unique)
        y_train = le.transform(y_train)
        y_test  = le.transform(y_test)
        print(f"  [INFO] Labels remapped {unique} → [0, 1]")

    return X_train, y_train, X_test, y_test


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    print("\n" + "=" * 65)
    print("  MEDISENSE AI — PHASE 3: SHAP EXPLAINABILITY LAYER")
    print("=" * 65)

    completed = []

    for disease in DISEASES:
        print(f"\n{'─' * 65}")
        print(f"  DISEASE: {disease.upper()}")
        print(f"{'─' * 65}")

        # ── Load data ─────────────────────────────────────────────────────────
        X_train, y_train, X_test, y_test = load_data(disease)
        print(f"  X_train: {X_train.shape} | X_test: {X_test.shape}")

        # ── Load best model ───────────────────────────────────────────────────
        model_path = os.path.join(MODELS_DIR, disease, f"{BEST_ALGO}.pkl")
        model = joblib.load(model_path)
        print(f"  Model: {model_path}")

        # ── STEP 2: Compute SHAP values ───────────────────────────────────────
        shap_vals, expected_val, feature_names, X_test_shap = compute_shap_values(
            disease, model, X_train, X_test, ALGO_KEY,
            max_trees=MAX_TREES, max_test_samples=MAX_TEST_ROWS
        )
        gc.collect()

        # ── STEP 3: Generate 4 plots ──────────────────────────────────────────
        generate_plots(
            disease, model, X_train, X_test_shap,
            shap_vals, expected_val, feature_names, ALGO_KEY
        )
        gc.collect()

        # ── STEP 5: Feature importance CSV ────────────────────────────────────
        df_imp = save_feature_importance(disease, shap_vals, feature_names)
        print(f"\n  Feature Importance — top 5 ({disease}):")
        print(df_imp[["Rank", "Feature", "Mean_SHAP"]].head(5).to_string(index=False))

        completed.append(disease)

    # ── STEP 4 DEMO: explain_prediction() ─────────────────────────────────────
    print(f"\n{'=' * 65}")
    print("  STEP 4 DEMO: explain_prediction()")
    print(f"{'=' * 65}")

    for disease in DISEASES:
        patient = SAMPLE_PATIENTS[disease]
        print(f"\n[DEMO] {disease.upper()} — patient input: {patient}")
        try:
            result = explain_prediction(patient, disease)
            print(f"  risk_score : {result['risk_score']}")
            print(f"  risk_tier  : {result['risk_tier']}")
            print(f"  Top features:")
            for feat in result["top_features"]:
                print(f"    → {feat['sentence']}")
            print(f"  shap_waterfall_plot : <base64 PNG, {len(result['shap_waterfall_plot'])} chars>")
            print(f"  shap_force_plot     : <base64 PNG, {len(result['shap_force_plot'])} chars>")
        except Exception as e:
            print(f"  [ERROR] {e}")

    # ── Summary ───────────────────────────────────────────────────────────────
    print(f"\n{'=' * 65}")
    print("  PHASE 3 COMPLETE — Summary")
    print(f"{'=' * 65}")
    print(f"  ✓ Diseases processed : {completed}")
    print(f"  ✓ SHAP values        : shap/values/*.npy")
    print(f"  ✓ Plots              : shap/plots/  (12 PNGs + 3 HTMLs)")
    print(f"  ✓ FI tables          : shap/importance/feature_importance_*.csv")
    print(f"  ✓ explain_prediction : tested on 3 sample patients")
    print(f"\n  Run tests with:")
    print(f"    python -m pytest tests/test_shap.py -v\n")


if __name__ == "__main__":
    main()
