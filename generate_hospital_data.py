"""
generate_hospital_data.py
Generates realistic synthetic hospital patient datasets for MediSense AI.
Mimics real clinical measurement distributions with deliberate imperfections
(missing values, zeros in clinical fields, class imbalance) to test the pipeline.
"""

import numpy as np
import pandas as pd
import os

np.random.seed(42)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)


def generate_diabetes_data(n=768):
    """Generate diabetes dataset with hospital-style column names."""
    outcome = np.random.choice([0, 1], size=n, p=[0.65, 0.35])

    data = pd.DataFrame({
        "No_of_Pregnancies": np.where(outcome == 1,
            np.random.poisson(4.5, n), np.random.poisson(2.5, n)),
        "Glucose_Level": np.where(outcome == 1,
            np.clip(np.random.normal(140, 30, n), 44, 199).astype(int),
            np.clip(np.random.normal(110, 25, n), 44, 199).astype(int)),
        "Blood_Pressure": np.clip(np.random.normal(72, 12, n), 24, 122).astype(int),
        "Skin_Thickness": np.clip(np.random.normal(29, 10, n), 7, 99).astype(int),
        "Insulin_Level": np.clip(np.random.normal(140, 80, n), 14, 846).astype(int),
        "Body_Mass_Index": np.round(np.clip(np.random.normal(32, 7, n), 18, 67), 1),
        "Pedigree_Function": np.round(np.clip(np.random.exponential(0.47, n), 0.08, 2.42), 3),
        "Patient_Age": np.where(outcome == 1,
            np.clip(np.random.normal(45, 12, n), 21, 81).astype(int),
            np.clip(np.random.normal(33, 10, n), 21, 81).astype(int)),
        "Diagnosis": outcome
    })

    for col in ["Glucose_Level", "Blood_Pressure", "Skin_Thickness", "Insulin_Level", "Body_Mass_Index"]:
        mask = np.random.random(n) < 0.05
        data.loc[mask, col] = 0

    for col in data.columns:
        mask = np.random.random(n) < 0.02
        data.loc[mask, col] = np.nan

    path = os.path.join(RAW_DIR, "hospital_diabetes_records.csv")
    data.to_csv(path, index=False)
    print("  [OK] Diabetes dataset: {} rows x {} cols -> {}".format(data.shape[0], data.shape[1], path))
    return data


def generate_heart_data(n=303):
    """Generate heart disease dataset with hospital-style column names."""
    target = np.random.choice([0, 1], size=n, p=[0.54, 0.46])

    data = pd.DataFrame({
        "Patient_Age": np.clip(np.random.normal(54, 9, n), 29, 77).astype(int),
        "Gender": np.random.choice([0, 1], size=n, p=[0.32, 0.68]),
        "Chest_Pain_Type": np.random.choice([0, 1, 2, 3], size=n, p=[0.05, 0.15, 0.30, 0.50]),
        "Resting_BP": np.where(target == 1,
            np.clip(np.random.normal(138, 18, n), 94, 200).astype(int),
            np.clip(np.random.normal(128, 15, n), 94, 200).astype(int)),
        "Cholesterol": np.clip(np.random.normal(246, 52, n), 126, 564).astype(int),
        "Fasting_Blood_Sugar": np.random.choice([0, 1], size=n, p=[0.85, 0.15]),
        "Rest_ECG": np.random.choice([0, 1, 2], size=n, p=[0.50, 0.45, 0.05]),
        "Max_Heart_Rate": np.where(target == 1,
            np.clip(np.random.normal(139, 22, n), 71, 202).astype(int),
            np.clip(np.random.normal(158, 19, n), 71, 202).astype(int)),
        "Exercise_Angina": np.where(target == 1,
            np.random.choice([0, 1], size=n, p=[0.45, 0.55]),
            np.random.choice([0, 1], size=n, p=[0.80, 0.20])),
        "ST_Depression": np.round(np.clip(np.random.exponential(1.0, n), 0, 6.2), 1),
        "ST_Slope": np.random.choice([0, 1, 2], size=n, p=[0.45, 0.35, 0.20]),
        "Major_Vessels": np.random.choice([0, 1, 2, 3], size=n, p=[0.55, 0.22, 0.13, 0.10]),
        "Thalassemia": np.random.choice([0, 1, 2], size=n, p=[0.55, 0.15, 0.30]),
        "Diagnosis": target
    })

    for col in ["Resting_BP", "Cholesterol", "Max_Heart_Rate"]:
        mask = np.random.random(n) < 0.03
        data.loc[mask, col] = 0

    for col in data.columns:
        mask = np.random.random(n) < 0.02
        data.loc[mask, col] = np.nan

    path = os.path.join(RAW_DIR, "hospital_heart_records.csv")
    data.to_csv(path, index=False)
    print("  [OK] Heart dataset: {} rows x {} cols -> {}".format(data.shape[0], data.shape[1], path))
    return data


def generate_liver_data(n=583):
    """Generate liver disease dataset with hospital-style column names."""
    target = np.random.choice([1, 2], size=n, p=[0.71, 0.29])

    data = pd.DataFrame({
        "Patient_Age": np.clip(np.random.normal(44, 16, n), 4, 90).astype(int),
        "Patient_Gender": np.where(
            np.random.random(n) < 0.76, "Male", "Female"),
        "Tot_Bilirubin": np.round(np.clip(np.random.exponential(3.0, n), 0.4, 75), 1),
        "Dir_Bilirubin": np.round(np.clip(np.random.exponential(1.5, n), 0.1, 19.7), 1),
        "Alk_Phosphotase": np.clip(np.random.lognormal(5.3, 0.6, n), 63, 2110).astype(int),
        "Alamine_Aminotrans": np.clip(np.random.lognormal(3.3, 0.8, n), 10, 2000).astype(int),
        "Aspartate_Aminotrans": np.clip(np.random.lognormal(3.5, 0.8, n), 10, 4929).astype(int),
        "Tot_Protiens": np.round(np.clip(np.random.normal(6.5, 1.0, n), 2.7, 9.6), 1),
        "Albumin_Level": np.round(np.clip(np.random.normal(3.1, 0.8, n), 0.9, 5.5), 1),
        "AG_Ratio": np.round(np.clip(np.random.normal(0.95, 0.32, n), 0.3, 2.8), 2),
        "Liver_Disease": target
    })

    for col in ["Tot_Bilirubin", "Albumin_Level", "Tot_Protiens"]:
        mask = np.random.random(n) < 0.03
        data.loc[mask, col] = 0

    for col in ["AG_Ratio", "Tot_Protiens", "Albumin_Level"]:
        mask = np.random.random(n) < 0.04
        data.loc[mask, col] = np.nan

    path = os.path.join(RAW_DIR, "hospital_liver_records.csv")
    data.to_csv(path, index=False)
    print("  [OK] Liver dataset: {} rows x {} cols -> {}".format(data.shape[0], data.shape[1], path))
    return data


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("GENERATING SYNTHETIC HOSPITAL DATASETS")
    print("=" * 60 + "\n")
    generate_diabetes_data()
    generate_heart_data()
    generate_liver_data()
    print("\n[OK] All datasets generated successfully.\n")
