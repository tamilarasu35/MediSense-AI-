# MediSense AI — Research Publication & Submission Guide

This guide provides step-by-step instructions for submitting the MediSense AI manuscript, dataset, and code repository to academic archives and journals.

---

## 1. arXiv Preprint Submission (Immediate)

- **Target Category**: `cs.LG` (Machine Learning) / `q-bio.QM` (Quantitative Methods)
- **Files to Upload**:
  - `paper/medisense_paper.tex`
  - `paper/references.bib`
  - All figures in `paper/figures/`
- **Submission Portal**: [https://arxiv.org/submit](https://arxiv.org/submit)
- **Title**: *MediSense AI: A Real-Time, Explainable Multi-Disease Prediction System Using Real Clinical Data*

---

## 2. Zenodo Dataset Publication (DOI Generation)

- **Portal**: [https://zenodo.org](https://zenodo.org)
- **Files to Upload**:
  - `data/processed/diabetes_cleaned.csv`
  - `data/processed/heart_cleaned.csv`
  - `data/processed/liver_cleaned.csv`
  - `data/processed/data_quality_report.txt`
- **Metadata**:
  - **Title**: Anonymised Hospital Patient Clinical Records for Multi-Disease Prediction (Diabetes, Heart, Liver)
  - **License**: Creative Commons Attribution 4.0 International (CC-BY-4.0)
  - **Access**: Open Access
- **Output**: Copy generated DOI (e.g., `10.5281/zenodo.XXXXX`) into README.md badge.

---

## 3. Journal Submission Strategy

### Primary Target: *Computers in Biology and Medicine* (Elsevier)
- **Impact Factor**: ~7.7
- **Scope**: Clinical decision support systems, XAI, machine learning in healthcare.
- **Format**: Upload `paper/medisense_paper.tex` compiled output PDF or Word format.

### Secondary Target / Backup: *IEEE Access*
- **Impact Factor**: ~3.9
- **Scope**: Open access rapid publication for multidisciplinary engineering & healthcare AI.
- **Format**: Standard IEEE 2-column LaTeX format (`IEEEtran.cls` included).

---

## 4. GitHub Repository Checklist

- [x] Comprehensive `README.md` with architecture diagram, installation steps, API docs
- [x] `requirements-api.txt` and `environment.yml`
- [x] Docker deployment configured (`docker-compose up`)
- [x] Pre-trained models stored in `models/`
- [x] CI/CD workflows in `.github/workflows/`
