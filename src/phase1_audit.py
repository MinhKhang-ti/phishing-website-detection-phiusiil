"""Phase 1: Data Understanding & Data Quality Audit for PhiUSIIL Phishing URL Dataset.

Read-only audit on data/raw/PhiUSIIL_Phishing_URL_Dataset.csv.
Does NOT modify raw data, perform cleaning, or train models.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


RAW_CSV = Path(__file__).resolve().parents[1] / "data" / "raw" / "PhiUSIIL_Phishing_URL_Dataset.csv"
OUT_JSON = Path(__file__).resolve().parents[1] / "reports" / "logs" / "phase1_audit_summary.json"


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
    """Approximate registered domain (eTLD+1) using common 2-level ccTLD rules (no external PSL)."""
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
    last_two = ".".join(parts[-2:])
    if last_two in multi_tlds and len(parts) >= 3:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def main() -> None:
    if not RAW_CSV.exists():
        raise FileNotFoundError(f"Dataset not found: {RAW_CSV}")

    df = pd.read_csv(RAW_CSV, low_memory=False)
    n_rows, n_cols = df.shape
    print(f"=== 1. SHAPE & SCHEMA ===")
    print(f"Rows: {n_rows:,} | Columns: {n_cols}")
    print(f"Memory usage: {df.memory_usage(deep=True).sum() / (1024**2):.2f} MB")

    print("\nColumn list and dtypes:")
    for idx, (col, dt) in enumerate(df.dtypes.items(), 1):
        nunique = df[col].nunique(dropna=False)
        sample_val = repr(df[col].iloc[0])
        if len(sample_val) > 55:
            sample_val = sample_val[:52] + "..."
        print(f"  {idx:2d}. {col:<28} {str(dt):<10} nunique={nunique:<8} ex={sample_val}")

    print("\n=== 2. TARGET DISTRIBUTION ===")
    label_counts = df["label"].value_counts(dropna=False)
    for k, v in label_counts.items():
        print(f"  label={k}: {v:,} ({v / n_rows * 100:.2f}%)")

    # Check row ordering by label
    transitions = int((df["label"].diff().fillna(0) != 0).sum())
    print(f"  Label transitions across row order: {transitions:,} (first 5 labels: {df['label'].head(5).tolist()}, last 5: {df['label'].tail(5).tolist()})")

    print("\n=== 3. MISSING & PSEUDO-MISSING VALUES ===")
    na_counts = df.isna().sum()
    na_nonzero = na_counts[na_counts > 0]
    print(f"  Standard NaN columns (>0): {len(na_nonzero)}")
    if len(na_nonzero) > 0:
        print(na_nonzero)

    obj_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    print(f"  String/object columns ({len(obj_cols)}): {obj_cols}")
    for col in obj_cols:
        s = df[col].astype(str)
        empty_cnt = int((df[col].isna() | (s.str.strip() == "")).sum())
        pseudo_cnt = int(s.str.strip().str.lower().isin({"nan", "null", "none", "n/a", "-"}).sum())
        print(f"    {col}: empty/ws={empty_cnt:,}, pseudo_missing={pseudo_cnt:,}")

    num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c != "label"]
    inf_total = int(np.isinf(df[num_cols].to_numpy(dtype=float)).sum())
    print(f"  Numeric columns ({len(num_cols)}), total +/-inf values: {inf_total}")

    print("\n=== 4. DUPLICATE & IDENTIFIER AUDIT ===")
    exact_dups = int(df.duplicated().sum())
    print(f"  Exact full-row duplicates: {exact_dups:,}")
    if "FILENAME" in df.columns:
        fn_unique = df["FILENAME"].nunique(dropna=False)
        print(f"  FILENAME unique count: {fn_unique:,} / {n_rows:,}")
        no_fn_dups = int(df.drop(columns=["FILENAME"]).duplicated().sum())
        print(f"  Duplicates excluding FILENAME: {no_fn_dups:,}")
        # Inspect FILENAME prefix/pattern by label
        fn_legit = df.loc[df["label"] == 1, "FILENAME"].head(3).tolist()
        fn_phish = df.loc[df["label"] == 0, "FILENAME"].head(3).tolist()
        print(f"  FILENAME examples legit(1): {fn_legit}")
        print(f"  FILENAME examples phish(0): {fn_phish}")
        fn_ext_legit = df.loc[df["label"] == 1, "FILENAME"].astype(str).str.extract(r"(\.[^.]+)$")[0].value_counts().head(5).to_dict()
        fn_ext_phish = df.loc[df["label"] == 0, "FILENAME"].astype(str).str.extract(r"(\.[^.]+)$")[0].value_counts().head(5).to_dict()
        fn_num_legit = df.loc[df["label"] == 1, "FILENAME"].astype(str).str.match(r"^\d+\.").mean()
        fn_num_phish = df.loc[df["label"] == 0, "FILENAME"].astype(str).str.match(r"^\d+\.").mean()
        print(f"  FILENAME extensions legit: {fn_ext_legit} | numeric-prefix rate: {fn_num_legit:.4f}")
        print(f"  FILENAME extensions phish: {fn_ext_phish} | numeric-prefix rate: {fn_num_phish:.4f}")

    url_raw_dups = int(df["URL"].duplicated().sum())
    url_norm = df["URL"].map(normalize_url)
    url_norm_dups = int(url_norm.duplicated().sum())
    url_norm_lbl = df.groupby(url_norm)["label"].nunique()
    url_conflict = int((url_norm_lbl > 1).sum())
    print(f"  Raw URL duplicates: {url_raw_dups:,}")
    print(f"  Normalized URL duplicates (ignore scheme/www/trailing slash): {url_norm_dups:,}")
    print(f"  Normalized URLs appearing in BOTH classes (label conflict): {url_conflict:,}")

    dom_raw_unique = df["Domain"].nunique()
    dom_norm = df["Domain"].map(normalize_domain)
    dom_norm_unique = dom_norm.nunique()
    etld1 = dom_norm.map(approx_etld1)
    etld1_unique = etld1.nunique()

    dom_lbl = df.groupby(dom_norm)["label"].nunique()
    dom_both = int((dom_lbl > 1).sum())
    etld1_lbl = df.groupby(etld1)["label"].nunique()
    etld1_both = int((etld1_lbl > 1).sum())

    print(f"  Raw Domain unique: {dom_raw_unique:,} | Normalized Domain unique: {dom_norm_unique:,} | Approx eTLD+1 unique: {etld1_unique:,}")
    print(f"  Normalized Domains in BOTH classes: {dom_both:,} | Approx eTLD+1 in BOTH classes: {etld1_both:,}")

    # Domain concentration
    dom_counts = dom_norm.value_counts()
    etld1_counts = etld1.value_counts()
    print(f"  URLs per normalized Domain: median={dom_counts.median():.1f}, mean={dom_counts.mean():.2f}, max={dom_counts.max():,}, >1 URL domains={(dom_counts > 1).sum():,}")
    print(f"  URLs per approx eTLD+1:    median={etld1_counts.median():.1f}, mean={etld1_counts.mean():.2f}, max={etld1_counts.max():,}, >1 URL eTLD+1={(etld1_counts > 1).sum():,}")
    print("  Top 10 approx eTLD+1 (overall):")
    for d_name, cnt in etld1_counts.head(10).items():
        l_rate = df.loc[etld1 == d_name, "label"].mean()
        print(f"    {d_name:<30} count={cnt:<6} legit_rate={l_rate:.3f}")

    print("\n=== 5. NUMERIC ANOMALY & RANGE AUDIT ===")
    const_cols = [c for c in num_cols if df[c].nunique(dropna=False) <= 1]
    neg_cols = {c: int((df[c] < 0).sum()) for c in num_cols if (df[c] < 0).any()}
    print(f"  Constant numeric columns: {const_cols}")
    print(f"  Columns with negative values: {neg_cols}")

    # Check binary columns
    binary_cols = [c for c in num_cols if set(df[c].dropna().unique()).issubset({0, 1})]
    print(f"  Binary (0/1) columns ({len(binary_cols)}): {binary_cols}")

    print("\n=== 6. COLLECTION BIAS & POTENTIAL LEAKAGE DIAGNOSTICS ===")
    # Scheme & www prefix by label
    scheme_legit = df.loc[df["label"] == 1, "URL"].astype(str).str.extract(r"^(https?)://", flags=re.I)[0].str.lower().value_counts(dropna=False).to_dict()
    scheme_phish = df.loc[df["label"] == 0, "URL"].astype(str).str.extract(r"^(https?)://", flags=re.I)[0].str.lower().value_counts(dropna=False).to_dict()
    www_legit = float(df.loc[df["label"] == 1, "URL"].astype(str).str.contains(r"^https?://www\.", case=False, regex=True).mean())
    www_phish = float(df.loc[df["label"] == 0, "URL"].astype(str).str.contains(r"^https?://www\.", case=False, regex=True).mean())
    print(f"  URL scheme legit(1): {scheme_legit} | www. rate: {www_legit:.4f}")
    print(f"  URL scheme phish(0): {scheme_phish} | www. rate: {www_phish:.4f}")

    # Single-feature ROC-AUC and Pearson correlation with label
    y = df["label"].to_numpy()
    auc_rows = []
    for c in num_cols:
        vals = df[c].to_numpy(dtype=float)
        if np.std(vals) == 0:
            continue
        corr = float(np.corrcoef(vals, y)[0, 1])
        auc = float(roc_auc_score(y, vals))
        auc_sym = max(auc, 1.0 - auc)
        auc_rows.append((c, corr, auc_sym, float(vals[y == 1].mean()), float(vals[y == 0].mean()), float(np.median(vals[y == 1])), float(np.median(vals[y == 0]))))

    auc_rows.sort(key=lambda x: x[2], reverse=True)
    print("\n  Top 20 numeric features by single-feature ROC-AUC (with label=1 legit vs label=0 phish):")
    print(f"  {'Feature':<28} {'Corr':>8} {'AUC':>8} {'Mean(1)':>10} {'Mean(0)':>10} {'Med(1)':>9} {'Med(0)':>9}")
    for c, corr, auc_s, m1, m0, md1, md0 in auc_rows[:20]:
        print(f"  {c:<28} {corr:>8.4f} {auc_s:>8.4f} {m1:>10.3f} {m0:>10.3f} {md1:>9.2f} {md0:>9.2f}")

    # Deep dive on URLSimilarityIndex and LineOfCode / HasTitle / IsHTTPS
    print("\n  Detailed quantile check on key suspicious / collection-sensitive features:")
    for feat in ["URLSimilarityIndex", "LineOfCode", "LargestLineLength", "NoOfExternalRef", "NoOfSelfRef", "URLTitleMatchScore", "DomainTitleMatchScore", "TLDLegitimateProb", "IsHTTPS"]:
        if feat in df.columns:
            q1 = df.loc[y == 1, feat].quantile([0, 0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 1.0]).to_dict()
            q0 = df.loc[y == 0, feat].quantile([0, 0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 1.0]).to_dict()
            print(f"  [{feat}]")
            print(f"    legit(1): min={q1[0]:.3f}, p05={q1[0.05]:.3f}, p25={q1[0.25]:.3f}, p50={q1[0.5]:.3f}, p75={q1[0.75]:.3f}, p95={q1[0.95]:.3f}, max={q1[1.0]:.3f}")
            print(f"    phish(0): min={q0[0]:.3f}, p05={q0[0.05]:.3f}, p25={q0[0.25]:.3f}, p50={q0[0.5]:.3f}, p75={q0[0.75]:.3f}, p95={q0[0.95]:.3f}, max={q0[1.0]:.3f}")
            if feat == "URLSimilarityIndex":
                eq100_1 = float((df.loc[y == 1, feat] == 100).mean())
                eq100_0 = float((df.loc[y == 0, feat] == 100).mean())
                print(f"    URLSimilarityIndex == 100 rate: legit(1)={eq100_1:.4f}, phish(0)={eq100_0:.4f}")

    # Check zero-content pages (LineOfCode <= 5 or HasTitle == 0)
    if "LineOfCode" in df.columns:
        loc_le5_1 = float((df.loc[y == 1, "LineOfCode"] <= 5).mean())
        loc_le5_0 = float((df.loc[y == 0, "LineOfCode"] <= 5).mean())
        print(f"  LineOfCode <= 5 rate: legit(1)={loc_le5_1:.4f}, phish(0)={loc_le5_0:.4f}")

    summary = {
        "rows": n_rows,
        "cols": n_cols,
        "label_counts": {str(k): int(v) for k, v in label_counts.items()},
        "exact_duplicates": exact_dups,
        "raw_url_duplicates": url_raw_dups,
        "normalized_url_duplicates": url_norm_dups,
        "normalized_url_label_conflicts": url_conflict,
        "raw_domain_unique": int(dom_raw_unique),
        "normalized_domain_unique": int(dom_norm_unique),
        "approx_etld1_unique": int(etld1_unique),
        "normalized_domain_both_classes": dom_both,
        "approx_etld1_both_classes": etld1_both,
        "top_auc_features": [
            {"feature": c, "corr": corr, "single_auc": auc_s}
            for c, corr, auc_s, *_ in auc_rows[:15]
        ],
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSaved audit JSON summary to {OUT_JSON}")


if __name__ == "__main__":
    main()
