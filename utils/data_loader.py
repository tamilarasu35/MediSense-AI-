"""
data_loader.py
Loads any hospital disease dataset by name, applies column remapping
from config/column_map.json, and provides standardised DataFrames.
"""

import os
import json
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
CONFIG_DIR = os.path.join(BASE_DIR, "config")

DATASET_FILES = {
    "diabetes": "hospital_diabetes_records.csv",
    "heart": "hospital_heart_records.csv",
    "liver": "hospital_liver_records.csv",
}


def _load_column_map():
    """Load column mapping configuration."""
    map_path = os.path.join(CONFIG_DIR, "column_map.json")
    with open(map_path, "r") as f:
        return json.load(f)


def load_dataset(name: str) -> pd.DataFrame:
    """
    Load a hospital dataset by name and apply column remapping.

    Parameters
    ----------
    name : str
        One of 'diabetes', 'heart', 'liver'

    Returns
    -------
    pd.DataFrame
        Dataset with standardised column names
    """
    name = name.lower()
    if name not in DATASET_FILES:
        raise ValueError(f"Unknown dataset '{name}'. Choose from: {list(DATASET_FILES.keys())}")

    file_path = os.path.join(RAW_DIR, DATASET_FILES[name])
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    df = pd.read_csv(file_path)
    
    # Apply column remapping
    col_map = _load_column_map()
    if name in col_map:
        df = df.rename(columns=col_map[name])

    print(f"\n{'=' * 50}")
    print(f"Dataset loaded: {name}, shape: {df.shape[0]}×{df.shape[1]}")
    print(f"{'=' * 50}")
    print(f"\nColumn dtypes:\n{df.dtypes}")
    print(f"\nFirst 5 rows:\n{df.head()}")

    return df


def load_all_datasets() -> dict:
    """
    Load all 3 hospital datasets with column remapping applied.

    Returns
    -------
    dict[str, pd.DataFrame]
        Dictionary mapping dataset name to DataFrame
    """
    datasets = {}
    for name in DATASET_FILES:
        datasets[name] = load_dataset(name)
    return datasets


if __name__ == "__main__":
    datasets = load_all_datasets()
    print("\n" + "=" * 50)
    print("ALL DATASETS LOADED SUCCESSFULLY")
    print("=" * 50)
    for name, df in datasets.items():
        print(f"  {name}: {df.shape}")
