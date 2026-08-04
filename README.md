# 🧠 MediSense AI: Explainable Multi-Disease Clinical Decision Support System

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-5.0.0-green.svg)](https://fastapi.tiangolo.com/)
[![MLflow](https://img.shields.io/badge/MLflow-2.15.0-blue.svg)](https://mlflow.org/)
[![Docker Compose](https://img.shields.io/badge/Docker%20Compose-Full%20Stack-blue)](https://www.docker.com/)

**MediSense AI** is a production-grade, real-time, explainable multi-disease prediction platform trained on anonymised real hospital patient records. It bridges the gap between machine learning models, clinical explainability (SHAP), and MLOps lifecycle management (drift monitoring & automated retraining).

---

## 🌟 Key Features

- **Multi-Disease Inference**: Parallel risk assessment across **Type 2 Diabetes**, **Cardiovascular Disease**, and **Liver Disease** (<500ms target latency).
- **Explainable AI (XAI)**: Powered by Tree-SHAP, translating risk scores into natural language clinical statements.
- **MLOps & Experiment Tracking**: Full MLflow integration for model registry, daily AUC performance drift monitoring, and monthly automated model retraining.
- **Microservices Deployment**: Orchestrated via Docker Compose (PostgreSQL, FastAPI Backend, MLflow Server, Streamlit UI).
- **Research Paper**: Full LaTeX manuscript targetted for *Computers in Biology and Medicine* / *IEEE Access*.

---

## 🏗️ System Architecture

```
                               ┌─────────────────────────┐
                               │   Streamlit / React     │
                               │   Clinical Dashboard    │
                               └────────────┬────────────┘
                                            │ HTTP / JSON
                                            ▼
┌───────────────────┐          ┌─────────────────────────┐
│   MLflow Server   │◄─────────┤   FastAPI Backend API   │
│   (Registry &     │          │   (Clinical Endpoints,  │
│   Experiment DB)  │          │    Audit & SHAP Engine) │
└───────────────────┘          └────────────┬────────────┘
                                            │ SQLAlchemy
                                            ▼
                               ┌─────────────────────────┐
                               │   PostgreSQL Database   │
                               │   (Patients, Records,   │
                               │    Predictions, Drift)  │
                               └─────────────────────────┘
```

---

## 🚀 Quick Start (Local Setup)

### 1. Clone & Setup Virtual Environment
```bash
git clone https://github.com/tamilarasu35/MediSense-AI-.git
cd "MediSense-AI-"
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\Activate.ps1
pip install -r requirements-api.txt
```

### 2. Run Pipeline Phases
```bash
# Phase 1: Data Engineering & Preprocessing
python run_phase1.py

# Phase 2: Model Training & Evaluation
python run_phase2.py

# Phase 3: SHAP Explainability Generation
python run_phase3.py

# Phase 7: MLOps, Retraining & Drift Monitor
python run_phase7.py
```

### 3. Launch Web Applications
- **FastAPI API Documentation**: `python api/main.py` -> Open [http://localhost:8000/docs](http://localhost:8000/docs)
- **Streamlit Clinical UI**: `streamlit run streamlit_app.py` -> Open [http://localhost:8501](http://localhost:8501)
- **MLflow Tracking UI**: `mlflow ui` -> Open [http://localhost:5000](http://localhost:5000)

---

## 🐳 Docker Full Stack Deployment

Run all 4 microservices simultaneously via Docker Compose:

```bash
docker-compose up --build
```

Services exposed:
- **FastAPI Backend**: `http://localhost:8000`
- **Streamlit UI**: `http://localhost:8501`
- **MLflow Server**: `http://localhost:5000`
- **PostgreSQL**: `localhost:5432`

---

## 📊 Benchmark Model Performance

| Disease | Best Algorithm | AUC-ROC | F1-Score | Precision | Recall | Stage |
|---------|----------------|---------|----------|-----------|--------|-------|
| **Diabetes** | Random Forest | **0.9367** | 0.7083 | 0.7556 | 0.6667 | Production |
| **Heart Disease** | Random Forest | **0.8425** | 0.6400 | 0.7619 | 0.5517 | Production |
| **Liver Disease** | Random Forest | **0.8638** | 0.2143 | 0.2727 | 0.1765 | Production |

---

## 📄 Research Paper & Citation

The complete LaTeX manuscript and references are available in the `paper/` directory:
- Manuscript: `paper/medisense_paper.tex`
- References: `paper/references.bib`
- Submission Guide: `paper/SUBMISSION_GUIDE.md`

```bibtex
@article{medisense2026,
  title={MediSense AI: A Real-Time, Explainable Multi-Disease Prediction System Using Real Clinical Data},
  author={MediSense AI Research Team},
  journal={IEEE Journal of Biomedical and Health Informatics},
  year={2026}
}
```
