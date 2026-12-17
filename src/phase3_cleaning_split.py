"""Phase 3: Data Cleaning, Group-Aware Split (by eTLD+1), and Train-Only Preprocessing.

Reads raw CSV (read-only), performs justified cleaning & deduplication,
re-encodes target as 1 = Phishing, 0 = Legitimate, splits into Train/Val/Test
using StratifiedGroupKFold on approx eTLD+1, verifies zero domain overlap,
and fits a leakage-free sklearn preprocessor strictly on Train.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler


ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "PhiUSIIL_Phishing_URL_Dataset.csv"
PROC_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "reports" / "figures"
LOG_JSON = ROOT / "reports" / "logs" / "phase3_cleaning_summary.json"
MODEL_DIR = ROOT / "models"


def normalize_url(url: str) -> str:
    s = str(url).strip().lower()
    s = re.sub(r"^https?://", "", s)
    s = re.sub(r"^www\.", "", s)
    return s.rstrip("/")


def normalize_domain(dom: str) -> str:
    s = str(dom).strip().lower()
    s = re.sub(r"^www\.", "", s)
    s = s.split(":")[0]
    return s.rstrip(".")


def approx_etld1(dom: str) -> str:
    d = normalize_domain(dom)
    if not d or re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", d):
        return d
    parts = [p for p in d.split(".") if p]
    if len(parts) <= 2:
        return d
    multi_tlds = {
        "co.uk", "org.uk", "ac.uk", "gov.uk",
        "com.au", "net.au", "org.au", "edu.au",
        "co.jp", "ne.jp", "or.jp", "ac.jp", "go.jp",
        "com.br", "com.cn", "com.tw", "com.hk", "com.vn",
        "co.in", "co.kr", "co.za", "co.nz", "co.id",
        "com.mx", "com.ar", "com.tr", "com.sg", "com.my",
    }
    if ".".join(parts[-2:]) in multi_tlds and len(parts) >= 3:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def main() -> None:
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    LOG_JSON.parent.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW_CSV, low_memory=False)
    raw_rows = len(df)

    # 1. Standardize target: 1 = Phishing (raw label=0), 0 = Legitimate (raw label=1)
    df["target"] = (df["label"] == 0).astype(int)

    # 2. Build normalization keys for deduplication and domain grouping
    df["url_norm"] = df["URL"].map(normalize_url)
    df["etld1"] = df["Domain"].map(approx_etld1)

    # 3. Remove normalized URLs with conflicting labels across rows
    lbl_per_url = df.groupby("url_norm")["target"].nunique()
    conflicting_urls = set(lbl_per_url[lbl_per_url > 1].index)
    conflict_rows = int(df["url_norm"].isin(conflicting_urls).sum())
    df_no_conflict = df[~df["url_norm"].isin(conflicting_urls)].copy()

    # 4. Deduplicate remaining same-class normalized URLs (keep first deterministically)
    before_dedup = len(df_no_conflict)
    df_clean = df_no_conflict.drop_duplicates(subset=["url_norm"], keep="first").reset_index(drop=True)
    same_class_dups_removed = before_dedup - len(df_clean)

    # 5. Drop pure identifier / high-cardinality raw text columns from modeling table
    # Keep etld1 and url_norm ONLY as split/audit metadata, NOT as model features
    drop_raw_cols = ["FILENAME", "URL", "Domain", "TLD", "Title", "label"]
    df_clean = df_clean.drop(columns=drop_raw_cols)

    meta_cols = ["url_norm", "etld1", "target"]
    numeric_feature_cols = [c for c in df_clean.columns if c not in meta_cols]

    # 6. Group-aware split by eTLD+1 (~71.4% Train / ~14.3% Val / ~14.3% Test via 7-fold StratifiedGroupKFold)
    sgkf = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=42)
    fold_ids = np.empty(len(df_clean), dtype=int)
    for fold_idx, (_, val_idx) in enumerate(sgkf.split(df_clean[numeric_feature_cols], df_clean["target"], df_clean["etld1"])):
        fold_ids[val_idx] = fold_idx

    test_mask = fold_ids == 0
    val_mask = fold_ids == 1
    train_mask = fold_ids >= 2

    train_df = df_clean.loc[train_mask].reset_index(drop=True)
    val_df = df_clean.loc[val_mask].reset_index(drop=True)
    test_df = df_clean.loc[test_mask].reset_index(drop=True)

    # 7. Strict Zero-Overlap Verification
    tr_doms = set(train_df["etld1"])
    va_doms = set(val_df["etld1"])
    te_doms = set(test_df["etld1"])
    assert len(tr_doms & va_doms) == 0, "eTLD+1 overlap between Train and Val!"
    assert len(tr_doms & te_doms) == 0, "eTLD+1 overlap between Train and Test!"
    assert len(va_doms & te_doms) == 0, "eTLD+1 overlap between Val and Test!"

    tr_urls = set(train_df["url_norm"])
    va_urls = set(val_df["url_norm"])
    te_urls = set(test_df["url_norm"])
    assert len(tr_urls & va_urls) == 0
    assert len(tr_urls & te_urls) == 0
    assert len(va_urls & te_urls) == 0

    # Save processed splits
    train_df.to_csv(PROC_DIR / "train.csv", index=False)
    val_df.to_csv(PROC_DIR / "val.csv", index=False)
    test_df.to_csv(PROC_DIR / "test.csv", index=False)

    # 8. Fit leakage-free preprocessor strictly on Train (demonstrated across all 50 numeric features)
    binary_cols = [c for c in numeric_feature_cols if set(train_df[c].unique()).issubset({0, 1})]
    cont_cols = [c for c in numeric_feature_cols if c not in binary_cols]
    skewed_cols = [c for c in cont_cols if abs(float(train_df[c].skew())) > 1.5]
    regular_cont_cols = [c for c in cont_cols if c not in skewed_cols]

    skewed_pipe = Pipeline([
        ("log1p", FunctionTransformer(np.log1p, validate=False)),
        ("scaler", StandardScaler()),
    ])
    preprocessor = ColumnTransformer(
        transformers=[
            ("skewed", skewed_pipe, skewed_cols),
            ("regular", StandardScaler(), regular_cont_cols),
            ("binary", "passthrough", binary_cols),
        ],
        remainder="drop",
    )

    X_train_proc = preprocessor.fit_transform(train_df[numeric_feature_cols])
    X_val_proc = preprocessor.transform(val_df[numeric_feature_cols])
    X_test_proc = preprocessor.transform(test_df[numeric_feature_cols])
    joblib.dump(preprocessor, MODEL_DIR / "phase3_preprocessor.joblib")

    # 9. Visualization: Preprocessing & Group Split Verification
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6))

    # Panel A: Split sizes and phishing rate
    split_names = ["Train\n(~71.4%)", "Validation\n(~14.3%)", "Test\n(~14.3%)"]
    split_dfs = [train_df, val_df, test_df]
    phish_cnts = [int((d["target"] == 1).sum()) for d in split_dfs]
    legit_cnts = [int((d["target"] == 0).sum()) for d in split_dfs]
    x = np.arange(3)
    axes[0].bar(x, legit_cnts, width=0.5, label="Legitimate (target=0)", color="#2b6cb0")
    axes[0].bar(x, phish_cnts, bottom=legit_cnts, width=0.5, label="Phishing (target=1)", color="#c53030")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(split_names)
    axes[0].set_ylabel("Number of Unique Normalized URLs")
    axes[0].set_title("eTLD+1 Group Split Sizes & Class Balance")
    for i, (l_c, p_c) in enumerate(zip(legit_cnts, phish_cnts)):
        tot = l_c + p_c
        axes[0].text(i, tot + 2500, f"{tot:,}\n(Phish {p_c/tot*100:.1f}%)", ha="center", va="bottom", fontsize=8.5)
    axes[0].set_ylim(0, max(l_c + p_c for l_c, p_c in zip(legit_cnts, phish_cnts)) * 1.18)
    axes[0].legend(fontsize=8)

    # Panel B: LineOfCode before vs after log1p + StandardScaler (Train)
    loc_idx = skewed_cols.index("LineOfCode")
    loc_raw = train_df["LineOfCode"].to_numpy()
    loc_scaled = X_train_proc[:, loc_idx]
    axes[1].hist(loc_raw[loc_raw <= 5000], bins=40, color="#718096", alpha=0.8)
    axes[1].set_title(f"LineOfCode Before Transform\n(skew={train_df['LineOfCode'].skew():.1f})")
    axes[1].set_xlabel("LineOfCode (clipped <= 5,000 for view)")
    axes[1].set_ylabel("Count")

    axes[2].hist(loc_scaled, bins=40, color="#2f855a", alpha=0.8)
    axes[2].set_title(f"After log1p + StandardScaler\n(Train skew={pd.Series(loc_scaled).skew():.2f})")
    axes[2].set_xlabel("Scaled log1p(LineOfCode) (Train)")
    axes[2].set_ylabel("Count")

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig07_preprocessing_and_group_split.png")
    plt.close(fig)

    summary = {
        "raw_rows": raw_rows,
        "conflicting_normalized_urls": len(conflicting_urls),
        "conflicting_rows_removed": conflict_rows,
        "same_class_duplicates_removed": same_class_dups_removed,
        "clean_rows": len(df_clean),
        "clean_unique_etld1": int(df_clean["etld1"].nunique()),
        "dropped_columns_raw": drop_raw_cols,
        "numeric_candidate_features": len(numeric_feature_cols),
        "skewed_cols_count": len(skewed_cols),
        "regular_cont_cols_count": len(regular_cont_cols),
        "binary_cols_count": len(binary_cols),
        "skewed_cols": skewed_cols,
        "regular_cont_cols": regular_cont_cols,
        "binary_cols": binary_cols,
        "splits": {
            name: {
                "rows": len(d),
                "phishing_target1": int((d["target"] == 1).sum()),
                "legitimate_target0": int((d["target"] == 0).sum()),
                "phishing_pct": round(float(d["target"].mean() * 100), 2),
                "unique_etld1": int(d["etld1"].nunique()),
            }
            for name, d in [("train", train_df), ("val", val_df), ("test", test_df)]
        },
        "overlap_etld1_train_val": len(tr_doms & va_doms),
        "overlap_etld1_train_test": len(tr_doms & te_doms),
        "overlap_etld1_val_test": len(va_doms & te_doms),
        "transformed_shapes": {
            "train": list(X_train_proc.shape),
            "val": list(X_val_proc.shape),
            "test": list(X_test_proc.shape),
        },
    }
    LOG_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in {"skewed_cols", "regular_cont_cols", "binary_cols"}}, indent=2))


if __name__ == "__main__":
    main()
