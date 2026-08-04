"""
mlflow_config.py
MediSense AI — Phase 7: MLflow Central Configuration
"""

import os
import mlflow

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRACKING_DB_PATH = os.path.join(BASE_DIR, "mlflow.db")
TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", f"sqlite:///{TRACKING_DB_PATH}")
EXPERIMENT_NAME = "MediSense-AI-MultiDisease"

def setup_mlflow():
    mlflow.set_tracking_uri(TRACKING_URI)
    experiment = mlflow.get_experiment_by_name(EXPERIMENT_NAME)
    if experiment is None:
        experiment_id = mlflow.create_experiment(EXPERIMENT_NAME)
    else:
        experiment_id = experiment.experiment_id
    mlflow.set_experiment(EXPERIMENT_NAME)
    return experiment_id

if __name__ == "__main__":
    setup_mlflow()
    print(f"[MLflow] Tracking URI set to: {TRACKING_URI}")
    print(f"[MLflow] Experiment '{EXPERIMENT_NAME}' initialized.")
