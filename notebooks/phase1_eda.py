"""
phase1_eda.py
Full Exploratory Data Analysis for MediSense AI Phase 1.
Generates all visualizations and statistical summaries for the 3 disease datasets.
"""

import os
import sys
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

PLOTS_DIR = os.path.join(BASE_DIR, "notebooks", "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)

COLORS = ["#2EC4B6", "#E71D36", "#FF9F1C", "#011627", "#7B2D8E"]
sns.set_style("whitegrid")
sns.set_context("notebook", font_scale=0.9)

TARGET_COL = {"diabetes": "Outcome", "heart": "target", "liver": "Dataset"}


def run_eda(datasets):
    """Run complete EDA on all 3 datasets."""
    print("\n" + "=" * 60)
    print("  STEP 4: EXPLORATORY DATA ANALYSIS (EDA)")
    print("=" * 60)

    for name, df in datasets.items():
        target = TARGET_COL[name]
        print("\n" + "-" * 50)
        print("  EDA: {} DATASET".format(name.upper()))
        print("-" * 50)

        _plot_distributions(df, name, target)
        _plot_correlation_heatmap(df, name, target)
        _plot_target_distribution(df, name, target)
        _plot_pairplot_top5(df, name, target)
        _plot_age_distribution(df, name, target)
        _print_statistical_summary(df, name)

    print("\n  [OK] All EDA plots saved to: {}".format(PLOTS_DIR))


def _plot_distributions(df, name, target):
    """Distribution histograms + KDE for every feature, colored by target."""
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if target in numeric_cols:
        numeric_cols.remove(target)

    n = len(numeric_cols)
    if n == 0:
        return

    cols_per_row = 3
    rows = (n + cols_per_row - 1) // cols_per_row
    fig, axes = plt.subplots(rows, cols_per_row, figsize=(5 * cols_per_row, 3.5 * rows))
    axes = np.array(axes).flatten()

    for i, col in enumerate(numeric_cols):
        ax = axes[i]
        for cls_val in sorted(df[target].unique()):
            subset = df[df[target] == cls_val][col].dropna()
            color_idx = int(cls_val) % len(COLORS)
            ax.hist(subset, bins=25, alpha=0.45, label="{}={}".format(target, int(cls_val)),
                    color=COLORS[color_idx], edgecolor="white", linewidth=0.3)
            if len(subset) > 1:
                try:
                    subset.plot.kde(ax=ax, color=COLORS[color_idx], linewidth=1.5)
                except Exception:
                    pass
        ax.set_title(col, fontsize=9, fontweight="bold")
        ax.legend(fontsize=7)
        ax.tick_params(labelsize=7)

    for j in range(i + 1, len(axes)):
        axes[j].set_visible(False)

    plt.suptitle("{} -- Feature Distributions by Target Class".format(name.upper()),
                 fontsize=13, fontweight="bold", y=1.01)
    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "{}_distributions.png".format(name))
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print("    Distribution plot -> {}".format(path))


def _plot_correlation_heatmap(df, name, target):
    """Correlation heatmap for all numeric features."""
    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.shape[1] < 2:
        return

    corr = numeric_df.corr()
    fig, ax = plt.subplots(figsize=(10, 8))
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    cmap = sns.diverging_palette(220, 20, as_cmap=True)
    sns.heatmap(corr, mask=mask, cmap=cmap, center=0, annot=True,
                fmt=".2f", square=True, linewidths=0.5, ax=ax,
                annot_kws={"size": 7}, cbar_kws={"shrink": 0.8})
    ax.set_title("{} -- Correlation Heatmap".format(name.upper()), fontsize=13, fontweight="bold")
    ax.tick_params(labelsize=8)
    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "{}_correlation_heatmap.png".format(name))
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print("    Correlation heatmap -> {}".format(path))


def _plot_target_distribution(df, name, target):
    """Bar chart of target class distribution with imbalance ratio."""
    counts = df[target].value_counts().sort_index()
    total = counts.sum()

    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(counts.index.astype(str), counts.values,
                  color=[COLORS[int(c) % len(COLORS)] for c in counts.index],
                  edgecolor="white", linewidth=1.5)

    for bar, val in zip(bars, counts.values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + total * 0.01,
                "{}\n({:.1f}%)".format(val, val / total * 100),
                ha="center", fontsize=9, fontweight="bold")

    majority = counts.max()
    minority = counts.min()
    ratio = majority / minority if minority > 0 else float("inf")
    ax.set_title("{} -- Target Distribution\nImbalance Ratio: {:.2f}:1".format(name.upper(), ratio),
                 fontsize=12, fontweight="bold")
    ax.set_xlabel("Target ({})".format(target), fontsize=10)
    ax.set_ylabel("Count", fontsize=10)
    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "{}_target_distribution.png".format(name))
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print("    Target distribution -> {}".format(path))


def _plot_pairplot_top5(df, name, target):
    """Pairplot of top-5 features most correlated with target."""
    numeric_df = df.select_dtypes(include=[np.number])
    if target not in numeric_df.columns or numeric_df.shape[1] < 3:
        return

    corr_with_target = numeric_df.corr()[target].drop(target).abs().sort_values(ascending=False)
    top5 = corr_with_target.head(5).index.tolist()

    plot_df = df[top5 + [target]].copy()
    plot_df[target] = plot_df[target].astype(int)

    g = sns.pairplot(plot_df, hue=target, palette=COLORS[:len(df[target].unique())],
                     diag_kind="kde", plot_kws={"alpha": 0.5, "s": 15},
                     height=1.8, aspect=1.1)
    g.figure.suptitle("{} -- Top-5 Correlated Features Pairplot".format(name.upper()),
                      fontsize=12, fontweight="bold", y=1.02)
    path = os.path.join(PLOTS_DIR, "{}_pairplot_top5.png".format(name))
    plt.savefig(path, dpi=120, bbox_inches="tight")
    plt.close()
    print("    Pairplot (top-5) -> {}".format(path))


def _plot_age_distribution(df, name, target):
    """Compare age distribution of hospital patients vs typical UCI benchmark."""
    age_col = None
    for candidate in ["Age", "age", "Patient_Age"]:
        if candidate in df.columns:
            age_col = candidate
            break
    if age_col is None:
        return

    uci_age_params = {
        "diabetes": {"mean": 33, "std": 12},
        "heart": {"mean": 54, "std": 9},
        "liver": {"mean": 44, "std": 16},
    }

    fig, ax = plt.subplots(figsize=(8, 4.5))

    hospital_ages = df[age_col].dropna()
    ax.hist(hospital_ages, bins=30, alpha=0.6, color=COLORS[0], edgecolor="white",
            label="Hospital Data (n={}, mean={:.1f})".format(len(hospital_ages), hospital_ages.mean()),
            density=True)
    hospital_ages.plot.kde(ax=ax, color=COLORS[0], linewidth=2, linestyle="-")

    params = uci_age_params.get(name, {"mean": 45, "std": 12})
    uci_ages = np.clip(np.random.normal(params["mean"], params["std"], 500), 18, 90)
    ax.hist(uci_ages, bins=30, alpha=0.35, color=COLORS[1], edgecolor="white",
            label="UCI Benchmark (simulated, mean={})".format(params["mean"]), density=True)
    pd.Series(uci_ages).plot.kde(ax=ax, color=COLORS[1], linewidth=2, linestyle="--")

    ax.set_title("{} -- Age Distribution: Hospital vs UCI Benchmark\n"
                 "(Research Gap: Real regional data vs 30-year-old benchmarks)".format(name.upper()),
                 fontsize=11, fontweight="bold")
    ax.set_xlabel("Age", fontsize=10)
    ax.set_ylabel("Density", fontsize=10)
    ax.legend(fontsize=9)
    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "{}_age_comparison.png".format(name))
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print("    Age comparison -> {}".format(path))


def _print_statistical_summary(df, name):
    """Print and save feature-wise statistical summary."""
    numeric_df = df.select_dtypes(include=[np.number])
    summary = numeric_df.describe().T
    summary["median"] = numeric_df.median()
    summary = summary[["count", "mean", "std", "min", "25%", "median", "75%", "max"]]

    print("\n    Statistical Summary -- {}:".format(name.upper()))
    print(summary.to_string())

    path = os.path.join(PLOTS_DIR, "{}_statistical_summary.csv".format(name))
    summary.to_csv(path)
    print("    Summary saved -> {}".format(path))


if __name__ == "__main__":
    from utils.data_loader import load_all_datasets
    datasets = load_all_datasets()
    run_eda(datasets)
