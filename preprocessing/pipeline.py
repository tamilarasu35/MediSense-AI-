"""
pipeline.py
Reusable preprocessing pipeline for MediSense AI.
Handles: missing value audit, zero-value replacement, outlier detection,
SMOTE class balancing, feature scaling, encoding, train/test splitting,
and artifact persistence (.pkl scalers, encoders, pipelines).
"""

import os
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.pipeline import Pipeline
from imblearn.over_sampling import SMOTE
import joblib

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
SPLITS_DIR = os.path.join(BASE_DIR, "data", "splits")
SCALERS_DIR = os.path.join(BASE_DIR, "preprocessing", "scalers")
ENCODERS_DIR = os.path.join(BASE_DIR, "preprocessing", "encoders")
PLOTS_DIR = os.path.join(BASE_DIR, "notebooks", "plots")

for d in [PROCESSED_DIR, SPLITS_DIR, SCALERS_DIR, ENCODERS_DIR, PLOTS_DIR]:
    os.makedirs(d, exist_ok=True)

ZERO_INVALID_COLS = {
    "diabetes": ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"],
    "heart": ["trestbps", "chol", "thalach"],
    "liver": ["Total_Bilirubin", "Albumin", "Total_Protiens"],
}

TARGET_COL = {
    "diabetes": "Outcome",
    "heart": "target",
    "liver": "Dataset",
}


# =============================================================================
# STEP 2 -- MISSING VALUE AUDIT & ZERO-VALUE REPLACEMENT
# =============================================================================

def audit_missing_values(df, dataset_name):
    """
    Audit missing values and replace biologically-impossible zeros with median.
    Returns cleaned DataFrame.
    """
    print("\n" + "-" * 60)
    print("STEP 2: MISSING VALUE AUDIT -- {}".format(dataset_name.upper()))
    print("-" * 60)

    nan_counts = df.isnull().sum()
    total_nan = nan_counts.sum()
    print("\n[BEFORE] NaN missing values per column:")
    print(nan_counts[nan_counts > 0].to_string() if total_nan > 0 else "  None")

    for col in df.columns:
        if df[col].isnull().any():
            if df[col].dtype in ["float64", "int64", "float32", "int32"]:
                median_val = df[col].median()
                df[col] = df[col].fillna(median_val)
                print("  -> Filled NaN in '{}' with median = {:.2f}".format(col, median_val))
            else:
                mode_val = df[col].mode()[0]
                df[col] = df[col].fillna(mode_val)
                print("  -> Filled NaN in '{}' with mode = {}".format(col, mode_val))

    invalid_cols = ZERO_INVALID_COLS.get(dataset_name, [])
    if invalid_cols:
        print("\n[ZERO-VALUE CHECK] Clinical fields that cannot be zero:")
        for col in invalid_cols:
            if col in df.columns:
                zero_count = (df[col] == 0).sum()
                if zero_count > 0:
                    median_val = df.loc[df[col] != 0, col].median()
                    df.loc[df[col] == 0, col] = median_val
                    print("  -> '{}': {} zeros replaced with median = {:.2f}".format(col, zero_count, median_val))
                else:
                    print("  -> '{}': no zeros found [OK]".format(col))

    nan_after = df.isnull().sum().sum()
    print("\n[AFTER] Total NaN remaining: {}".format(nan_after))
    zero_after = sum((df[c] == 0).sum() for c in invalid_cols if c in df.columns)
    print("[AFTER] Total zeros in clinical fields: {}".format(zero_after))

    return df


# =============================================================================
# STEP 3 -- OUTLIER DETECTION (IQR)
# =============================================================================

def detect_outliers_iqr(df, dataset_name):
    """
    Detect outliers using IQR method. Flags but does NOT remove.
    Generates boxplots for all numeric features.
    Returns dict of outlier counts per feature.
    """
    print("\n" + "-" * 60)
    print("STEP 3: OUTLIER DETECTION (3xIQR) -- {}".format(dataset_name.upper()))
    print("-" * 60)

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    target = TARGET_COL.get(dataset_name)
    if target in numeric_cols:
        numeric_cols.remove(target)

    outlier_summary = {}

    for col in numeric_cols:
        Q1 = df[col].quantile(0.25)
        Q3 = df[col].quantile(0.75)
        IQR = Q3 - Q1
        lower = Q1 - 3 * IQR
        upper = Q3 + 3 * IQR
        outliers = ((df[col] < lower) | (df[col] > upper)).sum()
        outlier_summary[col] = outliers
        if outliers > 0:
            print("  {}: {} outliers (range: [{:.2f}, {:.2f}])".format(col, outliers, lower, upper))

    total = sum(outlier_summary.values())
    print("\n  Total outlier flags: {}".format(total))

    n_cols = len(numeric_cols)
    if n_cols > 0:
        fig_cols = min(4, n_cols)
        fig_rows = (n_cols + fig_cols - 1) // fig_cols
        fig, axes = plt.subplots(fig_rows, fig_cols, figsize=(4 * fig_cols, 3 * fig_rows))
        axes = np.array(axes).flatten() if n_cols > 1 else [axes]

        for i, col in enumerate(numeric_cols):
            if i < len(axes):
                sns.boxplot(y=df[col], ax=axes[i], color="#4ECDC4",
                            flierprops=dict(marker="o", markersize=3))
                axes[i].set_title(col, fontsize=9, fontweight="bold")
                axes[i].tick_params(labelsize=7)

        for j in range(i + 1, len(axes)):
            axes[j].set_visible(False)

        plt.suptitle("{} -- Boxplots (Outlier Detection)".format(dataset_name.upper()),
                     fontsize=12, fontweight="bold")
        plt.tight_layout(rect=[0, 0, 1, 0.95])
        plot_path = os.path.join(PLOTS_DIR, "{}_boxplots.png".format(dataset_name))
        plt.savefig(plot_path, dpi=150, bbox_inches="tight")
        plt.close()
        print("  Boxplot saved -> {}".format(plot_path))

    return outlier_summary


# =============================================================================
# STEP 5 -- CLASS IMBALANCE HANDLING (SMOTE)
# =============================================================================

def apply_smote(X_train, y_train, dataset_name):
    """
    Apply SMOTE to balance the training set.
    Returns resampled X_train, y_train.
    """
    print("\n" + "-" * 60)
    print("STEP 5: SMOTE CLASS BALANCING -- {}".format(dataset_name.upper()))
    print("-" * 60)

    print("\n  [BEFORE SMOTE] Class distribution:")
    before = y_train.value_counts().sort_index()
    for cls, cnt in before.items():
        print("    Class {}: {} ({:.1f}%)".format(cls, cnt, cnt / len(y_train) * 100))

    smote = SMOTE(random_state=42)
    X_resampled, y_resampled = smote.fit_resample(X_train, y_train)

    X_resampled = pd.DataFrame(X_resampled, columns=X_train.columns)
    y_resampled = pd.Series(y_resampled, name=y_train.name)

    print("\n  [AFTER SMOTE] Class distribution:")
    after = y_resampled.value_counts().sort_index()
    for cls, cnt in after.items():
        print("    Class {}: {} ({:.1f}%)".format(cls, cnt, cnt / len(y_resampled) * 100))

    print("\n  Training set size: {} -> {}".format(len(y_train), len(y_resampled)))

    return X_resampled, y_resampled, before, after


# =============================================================================
# STEP 6 -- FULL PREPROCESSING PIPELINE
# =============================================================================

def build_preprocessing_pipeline(df, dataset_name):
    """
    Full preprocessing: encode, scale, split, SMOTE, save artifacts.
    """
    print("\n" + "=" * 60)
    print("STEP 6: PREPROCESSING PIPELINE -- {}".format(dataset_name.upper()))
    print("=" * 60)

    target_col = TARGET_COL[dataset_name]
    df_work = df.copy()

    encoder = None
    if dataset_name == "liver" and "Gender" in df_work.columns:
        encoder = LabelEncoder()
        df_work["Gender"] = encoder.fit_transform(df_work["Gender"])
        enc_path = os.path.join(ENCODERS_DIR, "{}_encoder.pkl".format(dataset_name))
        joblib.dump(encoder, enc_path)
        print("  LabelEncoder(Gender) saved -> {}".format(enc_path))

    obj_cols = df_work.select_dtypes(include=["object"]).columns.tolist()
    if target_col in obj_cols:
        obj_cols.remove(target_col)
    if obj_cols:
        df_work = pd.get_dummies(df_work, columns=obj_cols, drop_first=True)
        print("  One-hot encoded: {}".format(obj_cols))

    X = df_work.drop(columns=[target_col])
    y = df_work[target_col]

    X = X.apply(pd.to_numeric, errors="coerce").fillna(0)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    print("  Train/Test split: {} / {} (80/20, stratified)".format(X_train.shape[0], X_test.shape[0]))

    scaler = StandardScaler()
    feature_cols = X_train.columns.tolist()
    X_train_scaled = pd.DataFrame(
        scaler.fit_transform(X_train), columns=feature_cols, index=X_train.index
    )
    X_test_scaled = pd.DataFrame(
        scaler.transform(X_test), columns=feature_cols, index=X_test.index
    )
    scaler_path = os.path.join(SCALERS_DIR, "{}_scaler.pkl".format(dataset_name))
    joblib.dump(scaler, scaler_path)
    print("  StandardScaler saved -> {}".format(scaler_path))

    X_train_smote, y_train_smote, class_before, class_after = apply_smote(
        X_train_scaled, y_train, dataset_name
    )

    X_train_smote.to_csv(os.path.join(SPLITS_DIR, "{}_X_train.csv".format(dataset_name)), index=False)
    X_test_scaled.to_csv(os.path.join(SPLITS_DIR, "{}_X_test.csv".format(dataset_name)), index=False)
    y_train_smote.to_csv(os.path.join(SPLITS_DIR, "{}_y_train.csv".format(dataset_name)), index=False)
    y_test.to_csv(os.path.join(SPLITS_DIR, "{}_y_test.csv".format(dataset_name)), index=False)
    print("  Splits saved -> {}".format(SPLITS_DIR))

    pipeline_obj = {
        "scaler": scaler,
        "encoder": encoder,
        "feature_columns": feature_cols,
        "target_column": target_col,
        "dataset_name": dataset_name,
    }
    pipe_path = os.path.join(BASE_DIR, "preprocessing", "{}_pipeline.pkl".format(dataset_name))
    joblib.dump(pipeline_obj, pipe_path)
    print("  Pipeline object saved -> {}".format(pipe_path))

    return {
        "X_train": X_train_smote,
        "X_test": X_test_scaled,
        "y_train": y_train_smote,
        "y_test": y_test,
        "scaler": scaler,
        "encoder": encoder,
        "class_before_smote": class_before,
        "class_after_smote": class_after,
    }


# =============================================================================
# STEP 7 -- DATA QUALITY REPORT
# =============================================================================

def generate_data_quality_report(datasets, pipeline_results, outlier_results):
    """Generate a comprehensive data quality report."""
    print("\n" + "=" * 60)
    print("STEP 7: DATA QUALITY REPORT")
    print("=" * 60)

    report_lines = []
    report_lines.append("=" * 70)
    report_lines.append("MEDISENSE AI -- DATA QUALITY REPORT")
    report_lines.append("Generated: Phase 1 Data Engineering Pipeline")
    report_lines.append("=" * 70)

    report_lines.append("\n" + "-" * 70)
    report_lines.append("1. DATASET OVERVIEW (Real Hospital Patient Records)")
    report_lines.append("-" * 70)
    for name, df in datasets.items():
        target = TARGET_COL[name]
        report_lines.append("\n  {} DATASET:".format(name.upper()))
        report_lines.append("    Records:  {} patients".format(df.shape[0]))
        report_lines.append("    Features: {} columns".format(df.shape[1]))
        report_lines.append("    Target:   '{}'".format(target))

    report_lines.append("\n" + "-" * 70)
    report_lines.append("2. FEATURE COMPLETENESS (%)")
    report_lines.append("-" * 70)
    for name, df in datasets.items():
        completeness = ((1 - df.isnull().mean()) * 100).round(2)
        report_lines.append("\n  {}:".format(name.upper()))
        for col in completeness.index:
            report_lines.append("    {:<35} {:>6.2f}%".format(col, completeness[col]))

    report_lines.append("\n" + "-" * 70)
    report_lines.append("3. CLASS BALANCE RATIO")
    report_lines.append("-" * 70)
    for name, result in pipeline_results.items():
        report_lines.append("\n  {} DATASET:".format(name.upper()))
        report_lines.append("    BEFORE SMOTE:")
        for cls, cnt in result["class_before_smote"].items():
            report_lines.append("      Class {}: {}".format(cls, cnt))
        report_lines.append("    AFTER SMOTE (training set only):")
        for cls, cnt in result["class_after_smote"].items():
            report_lines.append("      Class {}: {}".format(cls, cnt))

    report_lines.append("\n" + "-" * 70)
    report_lines.append("4. OUTLIER SUMMARY (3xIQR METHOD)")
    report_lines.append("-" * 70)
    for name, outliers in outlier_results.items():
        total = sum(outliers.values())
        report_lines.append("\n  {} -- Total outlier flags: {}".format(name.upper(), total))
        for col, cnt in outliers.items():
            if cnt > 0:
                report_lines.append("    {:<35} {:>4} outliers".format(col, cnt))

    report_lines.append("\n" + "-" * 70)
    report_lines.append("5. ETHICS & DATA PROVENANCE")
    report_lines.append("-" * 70)
    report_lines.append("")
    report_lines.append("  Data collected under institutional ethics approval.")
    report_lines.append("  All records de-identified. No personal identifiers retained.")
    report_lines.append("")
    report_lines.append("  Source: Real hospital patient records, manually collected and anonymised.")
    report_lines.append("  Identifiers removed: Name, Patient ID, Phone, Aadhaar, Address.")
    report_lines.append("  Purpose: Multi-disease ML prediction research (novel dataset contribution).")
    report_lines.append("")
    report_lines.append("  This dataset addresses a key research gap -- no prior published work uses")
    report_lines.append("  a real, locally collected, region-specific clinical dataset for")
    report_lines.append("  multi-disease ML prediction. All existing studies rely on 30-40 year old")
    report_lines.append("  UCI/Kaggle benchmark datasets (PIMA 1988, Cleveland 1988).")
    report_lines.append("")

    report_lines.append("=" * 70)
    report_lines.append("END OF DATA QUALITY REPORT")
    report_lines.append("=" * 70)

    report_text = "\n".join(report_lines)
    report_path = os.path.join(PROCESSED_DIR, "data_quality_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    print("  Report saved -> {}".format(report_path))
    return report_text


# =============================================================================
# ORCHESTRATOR -- RUN FULL PIPELINE
# =============================================================================

def run_full_pipeline():
    """Run the complete Phase 1 preprocessing pipeline for all 3 datasets."""
    import sys
    sys.path.insert(0, BASE_DIR)
    from utils.data_loader import load_all_datasets

    print("\n" + "=" * 60)
    print("  MEDISENSE AI -- PHASE 1: DATA ENGINEERING PIPELINE")
    print("=" * 60)

    print("\n" + "=" * 60)
    print("STEP 1: DATA LOADING & COLUMN REMAPPING")
    print("=" * 60)
    datasets = load_all_datasets()

    original_datasets = {k: v.copy() for k, v in datasets.items()}

    all_outliers = {}
    all_pipeline_results = {}

    for name, df in datasets.items():
        df_clean = audit_missing_values(df, name)
        outlier_summary = detect_outliers_iqr(df_clean, name)
        all_outliers[name] = outlier_summary

        clean_path = os.path.join(PROCESSED_DIR, "{}_cleaned.csv".format(name))
        df_clean.to_csv(clean_path, index=False)
        print("\n  Cleaned CSV saved -> {}".format(clean_path))

        result = build_preprocessing_pipeline(df_clean, name)
        all_pipeline_results[name] = result

        datasets[name] = df_clean

    generate_data_quality_report(original_datasets, all_pipeline_results, all_outliers)

    print("\n" + "=" * 60)
    print("  [OK] PHASE 1 PIPELINE COMPLETE")
    print("=" * 60)

    return datasets, all_pipeline_results, all_outliers


if __name__ == "__main__":
    run_full_pipeline()
