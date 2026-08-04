"""
models.py
MediSense AI — Phase 5: Model Performance Router

Endpoints:
  GET /model/performance — Returns benchmark metrics for all 18 models
"""

import os
import sys

import pandas as pd
from fastapi import APIRouter, HTTPException

from api.schemas import ModelPerformanceResponse, ModelMetric

# Ensure project root is on sys.path
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

BENCHMARK_PATH = os.path.join(_PROJECT_ROOT, "benchmark_results.csv")

router = APIRouter(tags=["Models"])


@router.get(
    "/model/performance",
    response_model=ModelPerformanceResponse,
    summary="Get performance metrics for all 18 trained models",
)
def get_model_performance():
    """
    Load benchmark_results.csv and return JSON summary of all 18 model
    metrics across 3 diseases × 6 algorithms.
    Flags the currently active (best) model per disease.
    """
    if not os.path.exists(BENCHMARK_PATH):
        raise HTTPException(
            status_code=404,
            detail=f"benchmark_results.csv not found at {BENCHMARK_PATH}",
        )

    df = pd.read_csv(BENCHMARK_PATH)

    results = []
    for _, row in df.iterrows():
        results.append(
            ModelMetric(
                disease=row["Disease"],
                algorithm=row["Algorithm"],
                accuracy=round(float(row["Accuracy"]), 4),
                auc_roc=round(float(row["AUC_ROC"]), 4),
                precision=round(float(row["Precision"]), 4),
                recall=round(float(row["Recall"]), 4),
                f1=round(float(row["F1"]), 4),
                mcc=round(float(row["MCC"]), 4),
                cv_auc_mean=round(float(row["CV_AUC_Mean"]), 4),
                cv_auc_std=round(float(row["CV_AUC_Std"]), 4),
                is_best=bool(row["is_best"]),
            )
        )

    active_models = [
        f"{r.disease}/{r.algorithm}"
        for r in results
        if r.is_best
    ]

    return ModelPerformanceResponse(
        total_models=len(results),
        active_models=active_models,
        results=results,
    )
