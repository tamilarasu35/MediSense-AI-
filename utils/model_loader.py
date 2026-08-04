"""
model_loader.py
MediSense AI — Model & Scaler Loading Utilities
"""

import os
import joblib
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")
PREPROC_DIR = os.path.join(BASE_DIR, "preprocessing")
SPLITS_DIR = os.path.join(BASE_DIR, "data", "splits")


def load_model(disease: str, algorithm: str = "Random_Forest"):
    """Load a trained model for a disease."""
    algo_filename = algorithm.replace(" ", "_") + ".pkl"
    path = os.path.join(MODELS_DIR, disease, algo_filename)
    if not os.path.exists(path):
        # Fallback to Random_Forest
        path = os.path.join(MODELS_DIR, disease, "Random_Forest.pkl")
    return joblib.load(path)


def load_scaler(disease: str):
    """Load fitted StandardScaler for a disease."""
    path = os.path.join(PREPROC_DIR, "scalers", f"{disease}_scaler.pkl")
    if os.path.exists(path):
        return joblib.load(path)
    return None


def load_pipeline(disease: str):
    """Load preprocessing pipeline dict for a disease."""
    path = os.path.join(PREPROC_DIR, f"{disease}_pipeline.pkl")
    if os.path.exists(path):
        return joblib.load(path)
    return None


def load_train_data(disease: str):
    """Load X_train split for background SHAP computation."""
    path = os.path.join(SPLITS_DIR, f"{disease}_X_train.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    return None
