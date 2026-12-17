"""Generate two objective, rule-based correlation heatmaps on Train data:
1. fig05_correlation_heatmap.png: Top 20 features strictly by Mutual Information on Train (+ target).
2. fig05b_url_only_correlation.png: All 19 features in Set 3 (URL-Only Debiased) (+ target).
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "reports" / "figures"
P4_JSON = ROOT / "reports" / "logs" / "phase4_feature_selection.json"

plt.rcParams.update({"figure.dpi": 140, "font.size": 10})


def plot_corr_matrix(df: pd.DataFrame, cols: list[str], title: str, out_path: Path) -> None:
    corr_mat = df[cols].corr()
    n = len(cols)
    fig, ax = plt.subplots(figsize=(11.5, 9.5))
    im = ax.imshow(corr_mat.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(np.arange(n))
    ax.set_yticks(np.arange(n))
    ax.set_xticklabels(cols, rotation=45, ha="right", fontsize=8.5)
    ax.set_yticklabels(cols, fontsize=8.5)
    ax.set_title(title, fontsize=12, fontweight="bold")
    for i in range(n):
        for j in range(n):
            val = corr_mat.iloc[i, j]
            txt_color = "white" if abs(val) > 0.55 else "black"
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", color=txt_color, fontsize=6.5)
    fig.colorbar(im, ax=ax, fraction=0.042, pad=0.03)
    plt.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    train_df = pd.read_csv(PROC_DIR / "train.csv", low_memory=False)
    manifest = json.loads(P4_JSON.read_text(encoding="utf-8"))

    top20_mi = [r["feature"] for r in manifest["train_feature_ranking"][:20]]
    cols_a = ["target"] + top20_mi
    plot_corr_matrix(
        train_df,
        cols_a,
        "Pearson Correlation Matrix: Top 20 Features by Train Mutual Information (+ target)",
        FIG_DIR / "fig05_correlation_heatmap.png",
    )

    url_only_19 = manifest["feature_sets"]["set3_url_only_19"]
    cols_b = ["target"] + url_only_19
    plot_corr_matrix(
        train_df,
        cols_b,
        "Pearson Correlation Matrix: All 19 URL-Only Debiased Features (+ target)",
        FIG_DIR / "fig05b_url_only_correlation.png",
    )
    print("Generated fig05_correlation_heatmap.png and fig05b_url_only_correlation.png")


if __name__ == "__main__":
    main()
