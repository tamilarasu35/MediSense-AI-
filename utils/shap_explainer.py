"""
shap_explainer.py
MediSense AI — Phase 3: SHAP Explainability Layer

Provides:
  - get_explainer()        : Factory that selects the right SHAP explainer
  - compute_shap_values()  : Computes & saves SHAP arrays for one disease
  - generate_plots()       : Generates all 4 SHAP plot types
"""

import os
import gc
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shap

# ─── paths ────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHAP_DIR   = os.path.join(BASE_DIR, "shap_outputs")
VALUES_DIR = os.path.join(SHAP_DIR, "values")
PLOTS_DIR  = os.path.join(SHAP_DIR, "plots")
IMP_DIR    = os.path.join(SHAP_DIR, "importance")

for d in [VALUES_DIR, PLOTS_DIR, IMP_DIR]:
    os.makedirs(d, exist_ok=True)


# ─── top-feature per disease (for dependence plot) ────────────────────────────
TOP_FEATURE = {
    "diabetes": "Glucose",
    "heart":    "cp",
    "liver":    "Alamine_Aminotransferase",
}

# ─── clinical interpretations ─────────────────────────────────────────────────
CLINICAL_INTERP = {
    "Glucose":                  "Primary metabolic indicator for insulin resistance",
    "BMI":                      "Body mass index; obesity correlates with insulin resistance",
    "Age":                      "Older age increases cumulative metabolic risk",
    "BloodPressure":            "Elevated BP is a common comorbidity with diabetes",
    "Insulin":                  "Indirect marker of pancreatic beta-cell function",
    "DiabetesPedigreeFunction": "Genetic predisposition to diabetes from family history",
    "Pregnancies":              "Higher pregnancies increase gestational diabetes risk",
    "SkinThickness":            "Proxy for subcutaneous fat / insulin resistance",
    "cp":                       "Strongest angina symptom indicator for heart disease",
    "thalach":                  "Max heart rate achieved; lower values indicate poor cardiac reserve",
    "ca":                       "Number of major vessels coloured by fluoroscopy",
    "thal":                     "Thalassemia type; reversible defect indicates ischemia",
    "oldpeak":                  "ST depression induced by exercise versus rest",
    "exang":                    "Exercise-induced angina; direct cardiac stress indicator",
    "chol":                     "High cholesterol promotes coronary artery disease",
    "trestbps":                 "Resting blood pressure; hypertension risk marker",
    "slope":                    "Slope of peak exercise ST segment",
    "fbs":                      "Fasting blood sugar > 120 mg/dL indicates diabetes comorbidity",
    "restecg":                  "Resting ECG results; LVH indicates cardiac abnormality",
    "sex":                      "Male sex is associated with higher early cardiac risk",
    "Alamine_Aminotransferase": "Liver cell damage marker (ALT); elevated in hepatitis/NAFLD",
    "Total_Bilirubin":          "Indicates liver processing impairment and biliary obstruction",
    "Alkaline_Phosphotase":     "Elevated in liver and bone disease; biliary obstruction marker",
    "Aspartate_Aminotransferase": "AST elevation signals hepatocellular damage",
    "Total_Protiens":           "Low protein reflects impaired hepatic synthetic function",
    "Albumin":                  "Low albumin signals chronic liver disease and malnutrition",
    "Albumin_and_Globulin_Ratio": "Reversed ratio (A/G < 1) indicates liver/kidney disease",
    "Direct_Bilirubin":         "Conjugated bilirubin; elevated in cholestasis",
    "Gender":                   "Biological sex; males have higher hepatitis B/C susceptibility",
}


# ═══════════════════════════════════════════════════════════════════════════════
# 1. EXPLAINER FACTORY
# ═══════════════════════════════════════════════════════════════════════════════

def _subsample_forest(model, max_trees: int = 50):
    """
    Return a lightweight view of a RandomForest with fewer trees
    so TreeExplainer uses less RAM.
    Works by temporarily monkey-patching estimators_.
    Returns (patched_model, original_estimators).
    """
    from sklearn.ensemble import RandomForestClassifier
    if isinstance(model, RandomForestClassifier) and len(model.estimators_) > max_trees:
        original = model.estimators_
        import random
        model.estimators_ = random.sample(original, max_trees)
        return model, original
    return model, None


def get_explainer(model, X_train: pd.DataFrame, algorithm_name: str):
    """
    Returns the appropriate SHAP explainer for the given model type.

    Parameters
    ----------
    model          : Fitted sklearn / xgboost model
    X_train        : Training features (pd.DataFrame), used as background data
    algorithm_name : One of 'random_forest', 'xgboost', 'decision_tree',
                     'logistic_regression', 'svm', 'knn'
    """
    alg = algorithm_name.lower().replace(" ", "_").replace("-", "_")

    if alg in ("random_forest", "xgboost", "decision_tree"):
        return shap.TreeExplainer(model)

    elif alg == "logistic_regression":
        masker = shap.maskers.Independent(X_train)
        return shap.LinearExplainer(model, masker)

    else:  # SVM, KNN — model-agnostic
        masker = shap.maskers.Independent(X_train, max_samples=50)
        return shap.KernelExplainer(model.predict_proba, masker)


# ═══════════════════════════════════════════════════════════════════════════════
# 2. COMPUTE & SAVE SHAP VALUES
# ═══════════════════════════════════════════════════════════════════════════════

def compute_shap_values(disease: str, model, X_train: pd.DataFrame,
                        X_test: pd.DataFrame, algorithm_name: str = "random_forest",
                        max_trees: int = 50, max_test_samples: int = 200):
    """
    Computes SHAP values for (a subset of) the test set and saves .npy files.

    Parameters
    ----------
    max_trees        : Cap the Random Forest to this many trees for SHAP
                       (reduces peak RAM dramatically).
    max_test_samples : Only compute SHAP for this many test rows.

    Returns
    -------
    shap_vals     : np.ndarray  shape (n_samples, n_features)  — class-1 SHAP values
    expected_val  : float       — model base value (expected prediction)
    feature_names : list[str]
    """
    print(f"\n[SHAP] Computing values for {disease.upper()} ({algorithm_name}) …")

    # ── Subsample trees to reduce RAM ─────────────────────────────────────────
    patched_model, original_estimators = _subsample_forest(model, max_trees)
    n_trees_used = len(patched_model.estimators_) if hasattr(patched_model, 'estimators_') else '?'
    print(f"  Trees used for SHAP: {n_trees_used}")

    # ── Subsample test set ────────────────────────────────────────────────────
    if len(X_test) > max_test_samples:
        X_test_shap = X_test.sample(max_test_samples, random_state=42)
        print(f"  Test rows subsampled: {len(X_test)} → {max_test_samples}")
    else:
        X_test_shap = X_test

    gc.collect()
    explainer = get_explainer(patched_model, X_train, algorithm_name)

    # Compute raw SHAP values
    raw = explainer(X_test_shap)
    gc.collect()

    # ── handle both old-style list output and new Explanation objects ──────────
    if isinstance(raw, shap.Explanation):
        vals = raw.values          # shape: (n, features) or (n, features, 2)
        base = raw.base_values     # scalar or array
    else:
        vals = raw
        base = explainer.expected_value

    # For binary classifiers TreeExplainer returns shape (n, f, 2) or list of 2
    if isinstance(vals, list):          # old shap API
        shap_vals = vals[1]             # class-1
        ev = base[1] if hasattr(base, "__len__") else float(base)
    elif isinstance(vals, np.ndarray) and vals.ndim == 3:
        shap_vals = vals[:, :, 1]
        ev = float(base[0, 1]) if base.ndim == 2 else float(base[1])
    else:
        shap_vals = vals
        ev = float(np.mean(base)) if hasattr(base, "__len__") else float(base)

    feature_names = list(X_test_shap.columns)

    # Restore full forest (in-place patch reversal)
    if original_estimators is not None:
        model.estimators_ = original_estimators

    # ── save arrays ────────────────────────────────────────────────────────────
    sv_path = os.path.join(VALUES_DIR, f"shap_values_{disease}.npy")
    ev_path = os.path.join(VALUES_DIR, f"expected_value_{disease}.npy")
    np.save(sv_path, shap_vals)
    np.save(ev_path, np.array([ev]))
    print(f"  [OK] Saved shap_values  → {sv_path}")
    print(f"  [OK] Saved expected_val → {ev_path}")

    # ── log global importance ──────────────────────────────────────────────────
    mean_abs = np.abs(shap_vals).mean(axis=0)
    ranked   = sorted(zip(feature_names, mean_abs), key=lambda x: x[1], reverse=True)
    print(f"\n  Top-5 features by mean |SHAP| ({disease}):")
    for i, (feat, score) in enumerate(ranked[:5], 1):
        print(f"    {i}. {feat:<40} {score:.4f}")

    return shap_vals, ev, feature_names, X_test_shap


# ═══════════════════════════════════════════════════════════════════════════════
# 3. GENERATE ALL 4 PLOT TYPES
# ═══════════════════════════════════════════════════════════════════════════════

def generate_plots(disease: str, model, X_train: pd.DataFrame,
                   X_test_shap: pd.DataFrame, shap_vals: np.ndarray,
                   expected_val: float, feature_names: list,
                   algorithm_name: str = "random_forest"):
    """
    Generates all 4 SHAP plots for one disease and saves them.

    Plots produced
    ──────────────
    a) Beeswarm summary  → shap_summary_{disease}.png
    b) Waterfall         → shap_waterfall_{disease}_highrisk.png
    c) Force (HTML)      → shap_force_{disease}.html
    d) Dependence        → shap_dependence_{disease}_top1.png
    """
    print(f"\n[SHAP] Generating plots for {disease.upper()} …")

    # Build an shap.Explanation object for the modern API
    explanation = shap.Explanation(
        values     = shap_vals,
        base_values= np.full(len(shap_vals), expected_val),
        data       = X_test_shap.values,
        feature_names = feature_names,
    )

    # ── find highest-risk patient (within the SHAP subset) ────────────────────
    try:
        proba = model.predict_proba(X_test_shap)[:, 1]
    except Exception:
        proba = model.predict(X_test_shap).astype(float)
    high_risk_idx = int(np.argmax(proba))

    # ── (a) BEESWARM SUMMARY ──────────────────────────────────────────────────
    plt.figure(figsize=(12, 7))
    shap.plots.beeswarm(explanation, max_display=15, show=False)
    plt.title(f"SHAP Beeswarm — {disease.capitalize()} (Global Feature Importance)",
              fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    path_a = os.path.join(PLOTS_DIR, f"shap_summary_{disease}.png")
    plt.savefig(path_a, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] Beeswarm → {path_a}")

    # ── (b) WATERFALL — highest-risk patient ──────────────────────────────────
    plt.figure(figsize=(10, 7))
    shap.plots.waterfall(explanation[high_risk_idx], max_display=12, show=False)
    plt.title(
        f"SHAP Waterfall — {disease.capitalize()}\n"
        f"Highest-Risk Patient (risk={proba[high_risk_idx]:.3f})",
        fontsize=12, fontweight="bold"
    )
    plt.tight_layout()
    path_b = os.path.join(PLOTS_DIR, f"shap_waterfall_{disease}_highrisk.png")
    plt.savefig(path_b, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] Waterfall → {path_b}")

    # ── (c) FORCE PLOT — HTML ─────────────────────────────────────────────────
    shap.initjs()
    force_plot = shap.force_plot(
        base_value    = expected_val,
        shap_values   = shap_vals[high_risk_idx],
        features      = X_test_shap.iloc[high_risk_idx],
        feature_names = feature_names,
        matplotlib    = False,
    )
    path_c = os.path.join(PLOTS_DIR, f"shap_force_{disease}.html")
    shap.save_html(path_c, force_plot)
    print(f"  [OK] Force HTML → {path_c}")

    # ── (d) DEPENDENCE PLOT — top-1 feature ───────────────────────────────────
    top_feature = TOP_FEATURE.get(disease)
    # Fall back to highest mean-|SHAP| if specified feature is missing
    if top_feature not in feature_names:
        mean_abs   = np.abs(shap_vals).mean(axis=0)
        top_feature = feature_names[int(np.argmax(mean_abs))]
        print(f"  [WARN] Configured top feature not found; using '{top_feature}' instead")

    feat_idx = feature_names.index(top_feature)

    plt.figure(figsize=(9, 6))
    shap.dependence_plot(
        feat_idx,
        shap_vals,
        X_test_shap,
        feature_names = feature_names,
        show          = False,
        ax            = plt.gca(),
    )
    plt.title(
        f"SHAP Dependence — {disease.capitalize()}: {top_feature}",
        fontsize=12, fontweight="bold"
    )
    plt.tight_layout()
    path_d = os.path.join(PLOTS_DIR, f"shap_dependence_{disease}_top1.png")
    plt.savefig(path_d, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] Dependence → {path_d}")


# ═══════════════════════════════════════════════════════════════════════════════
# 4. FEATURE IMPORTANCE CSV
# ═══════════════════════════════════════════════════════════════════════════════

def save_feature_importance(disease: str, shap_vals: np.ndarray,
                            feature_names: list):
    """
    Saves feature_importance_{disease}.csv with Mean_SHAP, Rank,
    and Clinical_Interpretation columns.
    """
    mean_abs = np.abs(shap_vals).mean(axis=0)
    df = pd.DataFrame({
        "Feature":  feature_names,
        "Mean_SHAP": mean_abs,
    }).sort_values("Mean_SHAP", ascending=False).reset_index(drop=True)

    df["Rank"] = df.index + 1
    df["Clinical_Interpretation"] = df["Feature"].map(
        lambda f: CLINICAL_INTERP.get(f, "No clinical annotation available")
    )

    path = os.path.join(IMP_DIR, f"feature_importance_{disease}.csv")
    df.to_csv(path, index=False)
    print(f"  [OK] Feature importance CSV → {path}")
    return df
