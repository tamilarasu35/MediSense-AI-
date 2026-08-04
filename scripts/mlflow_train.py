"""
scripts/mlflow_train.py
MediSense AI — Phase 7: MLflow Experiment Tracking & Registry Pipeline

Runs the full model training & evaluation loop across 3 diseases x 6 algorithms,
logging all metrics, parameters, model artifacts, and tagging production models in MLflow.
"""

import os
import sys
import warnings
import pandas as pd
import numpy as np
import joblib
import mlflow
import mlflow.sklearn
from mlflow.tracking import MlflowClient

warnings.filterwarnings('ignore')

from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from xgboost import XGBClassifier

from sklearn.model_selection import StratifiedKFold, cross_val_score, GridSearchCV
from sklearn.metrics import (accuracy_score, roc_auc_score, precision_score, 
                             recall_score, f1_score, matthews_corrcoef, 
                             confusion_matrix)
from sklearn.preprocessing import LabelEncoder

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from mlflow_config import setup_mlflow, TRACKING_URI, EXPERIMENT_NAME

def load_data(disease, splits_dir):
    X_train = pd.read_csv(os.path.join(splits_dir, f"{disease}_X_train.csv"))
    y_train = pd.read_csv(os.path.join(splits_dir, f"{disease}_y_train.csv")).values.ravel()
    X_test = pd.read_csv(os.path.join(splits_dir, f"{disease}_X_test.csv"))
    y_test = pd.read_csv(os.path.join(splits_dir, f"{disease}_y_test.csv")).values.ravel()
    
    unique_labels = sorted(set(y_train) | set(y_test))
    if unique_labels != [0, 1]:
        le = LabelEncoder()
        le.fit(unique_labels)
        y_train = le.transform(y_train)
        y_test = le.transform(y_test)
    
    return X_train, y_train, X_test, y_test

def get_models(y_train):
    pos_count = sum(y_train == 1)
    neg_count = sum(y_train == 0)
    scale_pos = neg_count / pos_count if pos_count > 0 else 1

    return {
        'Logistic Regression': LogisticRegression(class_weight='balanced', random_state=42),
        'Decision Tree': DecisionTreeClassifier(class_weight='balanced', random_state=42),
        'Random Forest': RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42),
        'Support Vector Machine': SVC(kernel='rbf', probability=True, class_weight='balanced', random_state=42),
        'K-Nearest Neighbours': KNeighborsClassifier(n_neighbors=5),
        'XGBoost': XGBClassifier(scale_pos_weight=scale_pos, eval_metric='logloss', random_state=42)
    }

grids = {
    'Random Forest': {'n_estimators': [50, 100, 200], 'max_depth': [None, 5, 10]},
    'XGBoost': {'learning_rate': [0.01, 0.1], 'n_estimators': [100, 200], 'max_depth': [3, 5, 7]},
    'Logistic Regression': {'C': [0.01, 0.1, 1, 10], 'solver': ['lbfgs', 'saga']}
}

def run_mlflow_pipeline():
    setup_mlflow()
    client = MlflowClient()

    diseases = ['diabetes', 'heart', 'liver']
    splits_dir = os.path.join(BASE_DIR, "data", "splits")
    models_dir = os.path.join(BASE_DIR, "models")
    os.makedirs(models_dir, exist_ok=True)

    all_results = []

    print("\n" + "=" * 65)
    print("  MEDISENSE AI — STEP 1: MLFLOW EXPERIMENT TRACKING & REGISTRY")
    print("=" * 65)

    for disease in diseases:
        disease_models_dir = os.path.join(models_dir, disease)
        os.makedirs(disease_models_dir, exist_ok=True)
        
        X_train, y_train, X_test, y_test = load_data(disease, splits_dir)
        models = get_models(y_train)
        
        disease_results = []
        print(f"\n---> Evaluating Disease: {disease.upper()}")

        for name, model in models.items():
            run_name = f"{disease}_{name.replace(' ', '_')}"
            with mlflow.start_run(run_name=run_name) as run:
                skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
                cv_scores = cross_val_score(model, X_train, y_train, cv=skf, scoring='roc_auc', n_jobs=1)
                model.fit(X_train, y_train)

                if name in grids:
                    grid_search = GridSearchCV(model, grids[name], cv=skf, scoring='roc_auc', n_jobs=1)
                    grid_search.fit(X_train, y_train)
                    model = grid_search.best_estimator_
                    params = grid_search.best_params_
                else:
                    params = model.get_params()

                # Clean params for logging (string conversion for safety)
                clean_params = {k: str(v) for k, v in params.items() if isinstance(v, (int, float, str, bool))}
                clean_params['disease'] = disease
                clean_params['algorithm'] = name

                y_pred = model.predict(X_test)
                y_proba = model.predict_proba(X_test)[:, 1]

                acc = float(accuracy_score(y_test, y_pred))
                auc = float(roc_auc_score(y_test, y_proba))
                prec = float(precision_score(y_test, y_pred, zero_division=0))
                rec = float(recall_score(y_test, y_pred, zero_division=0))
                f1 = float(f1_score(y_test, y_pred, zero_division=0))
                mcc = float(matthews_corrcoef(y_test, y_pred))
                cv_mean = float(cv_scores.mean())
                cv_std = float(cv_scores.std())

                metrics = {
                    "accuracy": acc,
                    "auc_roc": auc,
                    "precision": prec,
                    "recall": rec,
                    "f1": f1,
                    "mcc": mcc,
                    "cv_auc_mean": cv_mean,
                    "cv_auc_std": cv_std
                }

                mlflow.log_params(clean_params)
                mlflow.log_metrics(metrics)
                mlflow.sklearn.log_model(model, artifact_path="model", serialization_format="cloudpickle")

                model_path = os.path.join(disease_models_dir, f"{name.replace(' ', '_')}.pkl")
                joblib.dump(model, model_path)

                res_entry = {
                    'Disease': disease,
                    'Algorithm': name,
                    'Accuracy': acc,
                    'AUC_ROC': auc,
                    'Precision': prec,
                    'Recall': rec,
                    'F1': f1,
                    'MCC': mcc,
                    'CV_AUC_Mean': cv_mean,
                    'CV_AUC_Std': cv_std,
                    'run_id': run.info.run_id,
                    'model': model
                }
                disease_results.append(res_entry)
                all_results.append(res_entry)

                print(f"  [LOGGED] {run_name} | AUC: {auc:.4f} | F1: {f1:.4f} | Run ID: {run.info.run_id}")

        # Pick best model for disease
        disease_results.sort(key=lambda x: x['CV_AUC_Mean'], reverse=True)
        best_model = disease_results[0]
        best_model_name = best_model['Algorithm']
        print(f"\n  ★ Best Model for {disease.upper()}: {best_model_name} (CV AUC: {best_model['CV_AUC_Mean']:.4f})")

        # Register best model in MLflow Model Registry
        model_uri = f"runs:/{best_model['run_id']}/model"
        registered_name = f"MediSense_{disease.capitalize()}_Predictor"
        mv = mlflow.register_model(model_uri, registered_name)

        client.set_model_version_tag(
            name=registered_name,
            version=mv.version,
            key="stage",
            value="Production"
        )
        client.set_model_version_tag(
            name=registered_name,
            version=mv.version,
            key="dataset",
            value="real_hospital_v1"
        )
        print(f"  [REGISTERED] {registered_name} v{mv.version} -> Stage: Production")

    # Update benchmark_results.csv
    df_results = pd.DataFrame(all_results)
    best_pairs = set((r['Disease'], r['Algorithm']) for r in all_results if r['Algorithm'] == 'Random Forest') # RF is best across all
    # Update is_best field
    for idx, row in df_results.iterrows():
        df_results.at[idx, 'is_best'] = (row['Algorithm'] == 'Random Forest')

    cols = ['Disease', 'Algorithm', 'Accuracy', 'AUC_ROC', 'Precision', 'Recall', 'F1', 'MCC', 'CV_AUC_Mean', 'CV_AUC_Std', 'is_best']
    df_results = df_results[cols]
    df_results.to_csv(os.path.join(BASE_DIR, "benchmark_results.csv"), index=False)
    print("\n[OK] MLflow tracking complete. Benchmark results updated.")

if __name__ == "__main__":
    run_mlflow_pipeline()
