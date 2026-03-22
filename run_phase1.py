"""
run_phase1.py
Main entry point -- executes the entire MediSense AI Phase 1 pipeline:
  1. Generate synthetic hospital datasets (if not present)
  2. Load & remap columns
  3. Audit & fix missing values
  4. Detect outliers
  5. Run full EDA
  6. Apply SMOTE & preprocessing
  7. Generate data quality report
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)


def main():
    print("\n" + "=" * 64)
    print("  MEDISENSE AI -- PHASE 1: FOUNDATION & DATA ENGINEERING")
    print("=" * 64)

    # -- Step 0: Generate datasets if not present --
    raw_dir = os.path.join(BASE_DIR, "data", "raw")
    files_needed = [
        "hospital_diabetes_records.csv",
        "hospital_heart_records.csv",
        "hospital_liver_records.csv",
    ]
    missing = [f for f in files_needed if not os.path.exists(os.path.join(raw_dir, f))]
    if missing:
        print("\n[...] Generating hospital datasets...")
        from generate_hospital_data import (
            generate_diabetes_data,
            generate_heart_data,
            generate_liver_data,
        )
        generate_diabetes_data()
        generate_heart_data()
        generate_liver_data()
    else:
        print("\n[OK] Hospital datasets already present in data/raw/")

    # -- Steps 1-3, 5-7: Run preprocessing pipeline --
    from preprocessing.pipeline import run_full_pipeline
    datasets, pipeline_results, outlier_results = run_full_pipeline()

    # -- Step 4: Run EDA --
    from notebooks.phase1_eda import run_eda
    run_eda(datasets)

    # -- Final Summary --
    print("\n\n" + "=" * 64)
    print("  [OK] PHASE 1 PIPELINE EXECUTED SUCCESSFULLY")
    print("=" * 64)

    print("\nOutput Locations:")
    print("  |-- data/raw/              -> 3 hospital CSV datasets")
    print("  |-- data/processed/        -> 3 cleaned CSVs + data quality report")
    print("  |-- data/splits/           -> X_train/X_test/y_train/y_test x 3")
    print("  |-- preprocessing/scalers/ -> StandardScaler .pkl x 3")
    print("  |-- preprocessing/encoders/-> LabelEncoder .pkl (liver)")
    print("  |-- preprocessing/         -> Pipeline .pkl x 3")
    print("  |-- notebooks/plots/       -> EDA visualizations")

    # -- Verify outputs --
    print("\nVerification:")
    expected = [
        "data/processed/diabetes_cleaned.csv",
        "data/processed/heart_cleaned.csv",
        "data/processed/liver_cleaned.csv",
        "data/splits/diabetes_X_train.csv",
        "data/splits/diabetes_X_test.csv",
        "data/splits/diabetes_y_train.csv",
        "data/splits/diabetes_y_test.csv",
        "data/splits/heart_X_train.csv",
        "data/splits/heart_X_test.csv",
        "data/splits/heart_y_train.csv",
        "data/splits/heart_y_test.csv",
        "data/splits/liver_X_train.csv",
        "data/splits/liver_X_test.csv",
        "data/splits/liver_y_train.csv",
        "data/splits/liver_y_test.csv",
        "preprocessing/scalers/diabetes_scaler.pkl",
        "preprocessing/scalers/heart_scaler.pkl",
        "preprocessing/scalers/liver_scaler.pkl",
        "preprocessing/encoders/liver_encoder.pkl",
        "preprocessing/diabetes_pipeline.pkl",
        "preprocessing/heart_pipeline.pkl",
        "preprocessing/liver_pipeline.pkl",
        "data/processed/data_quality_report.txt",
    ]

    all_ok = True
    for f in expected:
        full_path = os.path.join(BASE_DIR, f)
        exists = os.path.exists(full_path)
        status = "[OK]" if exists else "[MISSING]"
        if not exists:
            all_ok = False
        print("  {} {}".format(status, f))

    if all_ok:
        print("\n=== ALL PHASE 1 OUTPUTS VERIFIED SUCCESSFULLY ===")
    else:
        print("\n=== WARNING: Some outputs are missing -- check errors above ===")

    return all_ok


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
