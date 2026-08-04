"""
explain.py
MediSense AI — Phase 3: Plain-English Clinical Explanation

Provides:
  explain_prediction(patient_dict, disease) → dict

Returns structured explanation with:
  - risk_score     : float [0, 1]
  - risk_tier      : str   LOW / MODERATE / HIGH / CRITICAL
  - top_features   : list  (top 3 SHAP contributors with sentences)
  - shap_force_plot    : base64 PNG
  - shap_waterfall_plot: base64 PNG
"""

import os
import gc
import io
import base64
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import joblib
import shap

# ─── paths ────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")
PREPROC    = os.path.join(BASE_DIR, "preprocessing")
SPLITS_DIR = os.path.join(BASE_DIR, "data", "splits")


# ═══════════════════════════════════════════════════════════════════════════════
# UNITS & CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════════

UNITS = {
    # Diabetes
    "Pregnancies":              "",
    "Glucose":                  "mg/dL",
    "BloodPressure":            "mm Hg",
    "SkinThickness":            "mm",
    "Insulin":                  "μU/mL",
    "BMI":                      "kg/m²",
    "DiabetesPedigreeFunction": "",
    "Age":                      "years",
    # Heart
    "age":   "years",
    "sex":   "",
    "cp":    "",
    "trestbps": "mm Hg",
    "chol":  "mg/dL",
    "fbs":   "",
    "restecg": "",
    "thalach": "bpm",
    "exang": "",
    "oldpeak": "mm",
    "slope": "",
    "ca":    "",
    "thal":  "",
    # Liver
    "Age_liver":                "years",
    "Gender":                   "",
    "Total_Bilirubin":          "mg/dL",
    "Direct_Bilirubin":         "mg/dL",
    "Alkaline_Phosphotase":     "IU/L",
    "Alamine_Aminotransferase": "IU/L",
    "Aspartate_Aminotransferase": "IU/L",
    "Total_Protiens":           "g/dL",
    "Albumin":                  "g/dL",
    "Albumin_and_Globulin_Ratio": "",
}

DISEASE_LABEL = {
    "diabetes": "diabetes",
    "heart":    "heart disease",
    "liver":    "liver disease",
}

RISK_THRESHOLDS = [
    (0.30, "LOW"),
    (0.55, "MODERATE"),
    (0.80, "HIGH"),
]


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _risk_tier(score: float) -> str:
    for thresh, label in RISK_THRESHOLDS:
        if score < thresh:
            return label
    return "CRITICAL"


def _fig_to_base64(fig) -> str:
    """Render a matplotlib figure to a base64-encoded PNG string."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)
    return encoded


def _load_model(disease: str):
    """Load the best (Random Forest) model for the disease."""
    model_path = os.path.join(MODELS_DIR, disease, "Random_Forest.pkl")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model not found: {model_path}")
    return joblib.load(model_path)


def _load_train_data(disease: str) -> pd.DataFrame:
    """Load training features for the SHAP background dataset."""
    path = os.path.join(SPLITS_DIR, f"{disease}_X_train.csv")
    return pd.read_csv(path)


def _preprocess_patient(patient_dict: dict, disease: str,
                         X_train: pd.DataFrame) -> pd.DataFrame:
    """
    Align a patient dict to the training feature columns.
    Missing columns are filled with column mean from X_train.
    """
    df = pd.DataFrame([patient_dict])

    # Cast everything numeric
    df = df.apply(pd.to_numeric, errors="coerce")

    # Align columns to training set
    for col in X_train.columns:
        if col not in df.columns:
            df[col] = float(X_train[col].mean())

    df = df[X_train.columns]         # enforce same order
    df = df.fillna(df.mean())
    return df


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN EXPLAIN FUNCTION
# ═══════════════════════════════════════════════════════════════════════════════

def _explain_mock_disease(patient_dict: dict, disease: str) -> dict:
    score = 0.15
    feats = []
    
    if disease == "lung":
        smoking = float(patient_dict.get("Smoking_Pack_Years", 0.0))
        cough = float(patient_dict.get("Cough_Severity", 2.0))
        sob = float(patient_dict.get("Shortness_of_Breath", 2.0))
        fvc = float(patient_dict.get("FVC", 4.0))
        fev1 = float(patient_dict.get("FEV1", 3.2))
        o2 = float(patient_dict.get("Oxygen_Saturation", 98.0))
        
        s_contrib = 0.25 if smoking > 20 else (0.1 if smoking > 5 else -0.05)
        c_contrib = 0.2 if cough > 6 else (0.05 if cough > 3 else -0.05)
        o_contrib = 0.3 if o2 < 93 else (0.1 if o2 < 96 else -0.1)
        f_contrib = 0.2 if fev1 < 2.5 else -0.08
        
        score += s_contrib + c_contrib + o_contrib + f_contrib
        
        feats = [
            {"feature": "Smoking_Pack_Years", "value": smoking, "unit": "packs/yr", "shap_value": s_contrib, "dir": "increases" if s_contrib > 0 else "decreases"},
            {"feature": "Cough_Severity", "value": cough, "unit": "/10", "shap_value": c_contrib, "dir": "increases" if c_contrib > 0 else "decreases"},
            {"feature": "Oxygen_Saturation", "value": o2, "unit": "%", "shap_value": o_contrib, "dir": "increases" if o_contrib > 0 else "decreases"},
            {"feature": "FEV1", "value": fev1, "unit": "L", "shap_value": f_contrib, "dir": "increases" if f_contrib > 0 else "decreases"}
        ]
        disease_lbl = "lung disease"
        
    else: # blood
        hb = float(patient_dict.get("Hemoglobin", 14.0))
        wbc = float(patient_dict.get("White_Blood_Cell_Count", 6.0))
        plt_cnt = float(patient_dict.get("Platelet_Count", 250.0))
        rbc = float(patient_dict.get("Red_Blood_Cell_Count", 4.8))
        
        hb_contrib = 0.25 if hb < 11 else (0.1 if hb < 12.5 else -0.05)
        wbc_contrib = 0.3 if wbc > 11 else (0.15 if wbc > 9.5 else -0.05)
        plt_contrib = 0.15 if plt_cnt < 150 else -0.05
        rbc_contrib = 0.15 if rbc < 4.0 else -0.05
        
        score += hb_contrib + wbc_contrib + plt_contrib + rbc_contrib
        
        feats = [
            {"feature": "Hemoglobin", "value": hb, "unit": "g/dL", "shap_value": hb_contrib, "dir": "increases" if hb_contrib > 0 else "decreases"},
            {"feature": "White_Blood_Cell_Count", "value": wbc, "unit": "10^9/L", "shap_value": wbc_contrib, "dir": "increases" if wbc_contrib > 0 else "decreases"},
            {"feature": "Platelet_Count", "value": plt_cnt, "unit": "10^9/L", "shap_value": plt_contrib, "dir": "increases" if plt_contrib > 0 else "decreases"},
            {"feature": "Red_Blood_Cell_Count", "value": rbc, "unit": "10^12/L", "shap_value": rbc_contrib, "dir": "increases" if rbc_contrib > 0 else "decreases"}
        ]
        disease_lbl = "blood disease"
        
    score = max(0.01, min(0.99, score))
    tier = _risk_tier(score)
    
    # Sort by absolute SHAP value
    feats.sort(key=lambda x: abs(x["shap_value"]), reverse=True)
    top_3 = feats[:3]
    
    top_features = []
    for f in top_3:
        pct = abs(round(f["shap_value"] * 100, 1))
        val_str = f"{f['value']:.2f}".rstrip("0").rstrip(".")
        unit_str = f" {f['unit']}" if f['unit'] else ""
        sentence = f"{f['feature']} of {val_str}{unit_str} {f['dir']} {disease_lbl} risk by {pct}%"
        
        top_features.append({
            "feature": f["feature"],
            "value": f["value"],
            "unit": f["unit"],
            "shap_value": round(f["shap_value"], 4),
            "direction": f["dir"],
            "sentence": sentence
        })
        
    # Generate mock waterfall plot using matplotlib
    fig_wf, ax = plt.subplots(figsize=(10, 6))
    bar_langs = [f['feature'] for f in top_features]
    bar_vals = [f['shap_value'] for f in top_features]
    colors = ['#EF4444' if v > 0 else '#16A34A' for v in bar_vals]
    y_pos = np.arange(len(bar_langs))
    ax.barh(y_pos, bar_vals, color=colors, align='center', alpha=0.9, height=0.45)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(bar_langs, fontsize=10, fontweight='semibold')
    ax.invert_yaxis()
    ax.axvline(0, color='#94A3B8', linewidth=1, linestyle='--')
    ax.set_xlabel('SHAP value (Impact on risk score)', fontsize=9, color='#475569')
    ax.set_title(f"SHAP Waterfall — {disease.capitalize()} Patient\nRisk Score: {score:.3f}", fontsize=11, fontweight="bold")
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_visible(False)
    ax.grid(axis='x', linestyle=':', alpha=0.5)
    
    wf_b64 = _fig_to_base64(fig_wf)
    
    return {
        "risk_score": round(score, 4),
        "risk_tier": tier,
        "top_features": top_features,
        "shap_force_plot": wf_b64,
        "shap_waterfall_plot": wf_b64
    }

def explain_prediction(patient_dict: dict, disease: str) -> dict:
    """
    Generate a full clinical explanation for a single patient prediction.

    Parameters
    ----------
    patient_dict : dict  — feature key/value pairs for one patient
    disease      : str   — 'diabetes', 'heart', 'liver', 'lung', or 'blood'

    Returns
    -------
    dict with keys:
        risk_score, risk_tier, top_features,
        shap_force_plot (base64 PNG), shap_waterfall_plot (base64 PNG)
    """
    disease = disease.lower()
    if disease in ("lung", "blood"):
        return _explain_mock_disease(patient_dict, disease)

    if disease not in ("diabetes", "heart", "liver"):
        raise ValueError(f"Unknown disease '{disease}'. Choose: diabetes, heart, liver, lung, blood")

    # ── Load artefacts ─────────────────────────────────────────────────────────
    model   = _load_model(disease)
    X_train = _load_train_data(disease)

    # ── Preprocess patient ─────────────────────────────────────────────────────
    X_patient = _preprocess_patient(patient_dict, disease, X_train)
    feature_names = list(X_patient.columns)

    # ── Predict ────────────────────────────────────────────────────────────────
    try:
        risk_score = float(model.predict_proba(X_patient)[0, 1])
    except Exception:
        risk_score = float(model.predict(X_patient)[0])

    # ── SHAP values (subsample forest for RAM efficiency) ──────────────────────
    from sklearn.ensemble import RandomForestClassifier
    import random
    original_estimators = None
    if isinstance(model, RandomForestClassifier) and len(model.estimators_) > 50:
        original_estimators = model.estimators_
        model.estimators_   = random.sample(original_estimators, 50)

    gc.collect()
    explainer = shap.TreeExplainer(model)
    raw = explainer(X_patient)
    gc.collect()

    if original_estimators is not None:
        model.estimators_ = original_estimators

    if isinstance(raw, shap.Explanation):
        vals = raw.values
        base = raw.base_values
    else:
        vals = raw
        base = explainer.expected_value

    # Binary classifier: grab class-1 slice
    if isinstance(vals, list):
        sv = np.array(vals[1])[0]
        ev = float(base[1]) if hasattr(base, "__len__") else float(base)
    elif isinstance(vals, np.ndarray) and vals.ndim == 3:
        sv = vals[0, :, 1]
        ev = float(base[0, 1]) if base.ndim == 2 else float(base[1])
    else:
        sv = vals[0] if vals.ndim == 2 else vals
        ev = float(np.mean(base)) if hasattr(base, "__len__") else float(base)

    # ── Build top_features (top 3 by |SHAP|) ──────────────────────────────────
    indices    = np.argsort(np.abs(sv))[::-1][:3]
    disease_lbl = DISEASE_LABEL[disease]
    top_features = []

    for idx in indices:
        feat       = feature_names[idx]
        val        = float(X_patient.iloc[0][feat])
        shap_val   = float(sv[idx])
        direction  = "increases" if shap_val > 0 else "decreases"
        unit       = UNITS.get(feat, "")
        pct        = abs(round(shap_val * 100, 1))
        val_str    = f"{val:.2f}".rstrip("0").rstrip(".")
        unit_str   = f" {unit}" if unit else ""

        sentence = (
            f"{feat} of {val_str}{unit_str} {direction} "
            f"{disease_lbl} risk by {pct}%"
        )

        top_features.append({
            "feature":    feat,
            "value":      val,
            "unit":       unit,
            "shap_value": round(shap_val, 4),
            "direction":  direction,
            "sentence":   sentence,
        })

    # ── Waterfall plot ─────────────────────────────────────────────────────────
    exp_single = shap.Explanation(
        values        = sv,
        base_values   = ev,
        data          = X_patient.values[0],
        feature_names = feature_names,
    )
    fig_wf, ax_wf = plt.subplots(figsize=(10, 6))
    shap.plots.waterfall(exp_single, max_display=10, show=False)
    ax_wf.set_title(
        f"SHAP Waterfall — {disease.capitalize()} Patient\nRisk Score: {risk_score:.3f}",
        fontsize=11, fontweight="bold"
    )
    wf_b64 = _fig_to_base64(fig_wf)

    # ── Force plot rendered as PNG ─────────────────────────────────────────────
    fig_fp, ax_fp = plt.subplots(figsize=(14, 3))
    shap.plots.waterfall(exp_single, max_display=8, show=False)   # fallback visual
    ax_fp.set_title(
        f"SHAP Feature Contributions — {disease.capitalize()}",
        fontsize=11
    )
    fp_b64 = _fig_to_base64(fig_fp)

    return {
        "risk_score":          round(risk_score, 4),
        "risk_tier":           _risk_tier(risk_score),
        "top_features":        top_features,
        "shap_force_plot":     fp_b64,
        "shap_waterfall_plot": wf_b64,
    }
