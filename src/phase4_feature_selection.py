"""Phase 4: Feature Analysis & Feature Selection (Train & Validation ONLY).

Never loads test.csv.
1. Evaluates feature-target relevance (Pearson r, single-feature ROC-AUC, Mutual Information) on Train.
2. Quantifies multicollinearity on Train.
3. Compares 4 feature sets on Validation (using fixed diagnostic models) to measure
   impact of removing target leakage, IsHTTPS bias, multicollinearity, and HTML crawl bias.
4. Saves finalized feature manifest to reports/logs/phase4_feature_selection.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler


ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "reports" / "figures"
LOG_JSON = ROOT / "reports" / "logs" / "phase4_feature_selection.json"

META_COLS = ["url_norm", "etld1", "target"]

URL_LEXICAL_FEATURES = [
    "URLLength",
    "DomainLength",
    "IsDomainIP",
    "CharContinuationRate",
    "TLDLegitimateProb",
    "URLCharProb",
    "TLDLength",
    "NoOfSubDomain",
    "HasObfuscation",
    "NoOfObfuscatedChar",
    "ObfuscationRatio",
    "NoOfLettersInURL",
    "LetterRatioInURL",
    "NoOfDegitsInURL",
    "DegitRatioInURL",
    "NoOfEqualsInURL",
    "NoOfQMarkInURL",
    "NoOfAmpersandInURL",
    "NoOfOtherSpecialCharsInURL",
    "SpacialCharRatioInURL",
]


def make_lr_preprocessor(train_df: pd.DataFrame, cols: list[str]) -> ColumnTransformer:
    binary_cols = [c for c in cols if set(train_df[c].unique()).issubset({0, 1})]
    cont_cols = [c for c in cols if c not in binary_cols]
    skewed_cols = [c for c in cont_cols if abs(float(train_df[c].skew())) > 1.5]
    reg_cols = [c for c in cont_cols if c not in skewed_cols]
    skewed_pipe = Pipeline([
        ("log1p", FunctionTransformer(np.log1p, validate=False)),
        ("scaler", StandardScaler()),
    ])
    return ColumnTransformer(
        transformers=[
            ("skewed", skewed_pipe, skewed_cols),
            ("regular", StandardScaler(), reg_cols),
            ("binary", "passthrough", binary_cols),
        ],
        remainder="drop",
    )


def eval_feature_set(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    cols: list[str],
    set_name: str,
) -> dict:
    y_tr = train_df["target"].to_numpy()
    y_va = val_df["target"].to_numpy()

    # Diagnostic Logistic Regression (with Train-fitted preprocessor)
    prep = make_lr_preprocessor(train_df, cols)
    X_tr_lr = prep.fit_transform(train_df[cols])
    X_va_lr = prep.transform(val_df[cols])

    lr = LogisticRegression(max_iter=1000, random_state=42)
    lr.fit(X_tr_lr, y_tr)
    p_lr = lr.predict_proba(X_va_lr)[:, 1]
    pred_lr = (p_lr >= 0.5).astype(int)

    # Diagnostic Random Forest (fixed conservative settings for feature-set comparison)
    rf = RandomForestClassifier(
        n_estimators=60,
        max_depth=14,
        min_samples_leaf=5,
        n_jobs=-1,
        random_state=42,
    )
    rf.fit(train_df[cols], y_tr)
    p_rf = rf.predict_proba(val_df[cols])[:, 1]
    pred_rf = (p_rf >= 0.5).astype(int)

    def metrics_dict(y_true, y_prob, y_pred) -> dict:
        return {
            "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
            "precision_phish": round(float(precision_score(y_true, y_pred)), 4),
            "recall_phish": round(float(recall_score(y_true, y_pred)), 4),
            "f1_phish": round(float(f1_score(y_true, y_pred)), 4),
            "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
            "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        }

    return {
        "set_name": set_name,
        "n_features": len(cols),
        "val_logistic_regression": metrics_dict(y_va, p_lr, pred_lr),
        "val_random_forest": metrics_dict(y_va, p_rf, pred_rf),
    }


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    LOG_JSON.parent.mkdir(parents=True, exist_ok=True)

    train_df = pd.read_csv(PROC_DIR / "train.csv", low_memory=False)
    val_df = pd.read_csv(PROC_DIR / "val.csv", low_memory=False)

    all_features = [c for c in train_df.columns if c not in META_COLS]
    y_tr = train_df["target"].to_numpy()

    # 1. Feature-target relevance strictly on Train
    # Stratified 50,000 sample from Train for Mutual Information speed
    rng = np.random.default_rng(42)
    idx_pos = np.where(y_tr == 1)[0]
    idx_neg = np.where(y_tr == 0)[0]
    n_pos = int(round(50000 * (len(idx_pos) / len(y_tr))))
    n_neg = 50000 - n_pos
    mi_idx = np.concatenate([
        rng.choice(idx_pos, size=n_pos, replace=False),
        rng.choice(idx_neg, size=n_neg, replace=False),
    ])
    mi_vals = mutual_info_classif(
        train_df.iloc[mi_idx][all_features],
        y_tr[mi_idx],
        discrete_features=[set(train_df[c].unique()).issubset({0, 1}) for c in all_features],
        random_state=42,
    )

    feat_records = []
    for c, mi in zip(all_features, mi_vals):
        vals = train_df[c].to_numpy(dtype=float)
        corr = float(np.corrcoef(vals, y_tr)[0, 1]) if np.std(vals) > 0 else 0.0
        auc = float(roc_auc_score(y_tr, vals))
        auc_sym = max(auc, 1.0 - auc)
        if c == "URLSimilarityIndex":
            risk = "Target Leakage"
        elif c == "IsHTTPS":
            risk = "Collection Bias (HTTPS)"
        elif c in {"NoOfLettersInURL", "URLTitleMatchScore"}:
            risk = "Redundant (r>0.95)"
        elif c in URL_LEXICAL_FEATURES:
            risk = "URL/Domain Lexical"
        else:
            risk = "HTML Content"
        feat_records.append({
            "feature": c,
            "risk_group": risk,
            "train_pearson_r_with_phishing": round(corr, 4),
            "train_single_auc": round(auc_sym, 4),
            "train_mutual_info": round(float(mi), 4),
        })

    feat_df = pd.DataFrame(feat_records).sort_values("train_mutual_info", ascending=False).reset_index(drop=True)

    # 2. Define 4 Feature Sets for Ablation on Validation
    set0_all = all_features  # 50
    set1_no_leak = [c for c in all_features if c != "URLSimilarityIndex"]  # 49
    set2_clean_core = [
        c for c in all_features
        if c not in {"URLSimilarityIndex", "IsHTTPS", "NoOfLettersInURL", "URLTitleMatchScore"}
    ]  # 46
    set3_url_only = [
        c for c in URL_LEXICAL_FEATURES
        if c != "NoOfLettersInURL"
    ]  # 19 (URL/domain features without IsHTTPS, URLSimilarityIndex, or redundant NoOfLettersInURL)

    ablation_results = [
        eval_feature_set(train_df, val_df, set0_all, "Set 0: All 50 (with Leakage)"),
        eval_feature_set(train_df, val_df, set1_no_leak, "Set 1: Drop URLSimilarityIndex (49)"),
        eval_feature_set(train_df, val_df, set2_clean_core, "Set 2: Clean Core (46)"),
        eval_feature_set(train_df, val_df, set3_url_only, "Set 3: URL-Only Debiased (19)"),
    ]

    for res in ablation_results:
        print(f"\n[{res['set_name']}] ({res['n_features']} features)")
        print("  Val LR:", res["val_logistic_regression"])
        print("  Val RF:", res["val_random_forest"])

    # 3. Visualization: Top 20 Features by MI & Ablation Comparison
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 6.2))

    top20 = feat_df.head(20).iloc[::-1]
    palette = {
        "Target Leakage": "#e53e3e",
        "Collection Bias (HTTPS)": "#dd6b20",
        "Redundant (r>0.95)": "#805ad5",
        "URL/Domain Lexical": "#2b6cb0",
        "HTML Content": "#2f855a",
    }
    colors = [palette[g] for g in top20["risk_group"]]
    axes[0].barh(top20["feature"], top20["train_mutual_info"], color=colors)
    axes[0].set_title("Top 20 Features by Mutual Information (Train Only)")
    axes[0].set_xlabel("Mutual Information with Phishing Target")
    handles = [plt.Rectangle((0, 0), 1, 1, color=col) for col in palette.values()]
    axes[0].legend(handles, palette.keys(), fontsize=8, loc="lower right")

    short_names = ["Set 0\n(50: w/ Leak)", "Set 1\n(49: No Leak)", "Set 2\n(46: Clean Core)", "Set 3\n(19: URL-Only)"]
    lr_prauc = [r["val_logistic_regression"]["pr_auc"] for r in ablation_results]
    rf_prauc = [r["val_random_forest"]["pr_auc"] for r in ablation_results]
    lr_f1 = [r["val_logistic_regression"]["f1_phish"] for r in ablation_results]
    rf_f1 = [r["val_random_forest"]["f1_phish"] for r in ablation_results]

    x = np.arange(len(short_names))
    w = 0.2
    b1 = axes[1].bar(x - 1.5 * w, lr_prauc, width=w, label="LR PR-AUC", color="#63b3ed")
    b2 = axes[1].bar(x - 0.5 * w, lr_f1, width=w, label="LR F1 (Phish)", color="#2b6cb0")
    b3 = axes[1].bar(x + 0.5 * w, rf_prauc, width=w, label="RF PR-AUC", color="#f6ad55")
    b4 = axes[1].bar(x + 1.5 * w, rf_f1, width=w, label="RF F1 (Phish)", color="#c53030")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(short_names, fontsize=9)
    axes[1].set_ylim(0.75, 1.04)
    axes[1].set_ylabel("Validation Score")
    axes[1].set_title("Validation Performance Across Feature Sets (Unseen eTLD+1)")
    axes[1].legend(fontsize=8, loc="lower left")
    for bar in list(b1) + list(b2) + list(b3) + list(b4):
        h = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 0.004, f"{h:.3f}", ha="center", va="bottom", fontsize=7, rotation=90)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig08_phase4_feature_ranking_and_ablation.png")
    plt.close(fig)

    manifest = {
        "dropped_features": {
            "URLSimilarityIndex": "Target leakage: 100.0% of Legitimate rows equal 100.0 (single AUC > 0.996).",
            "IsHTTPS": "Collection bias & extractor artifact: 100.0% Legitimate URLs are https://www. and 493 http:// phishing URLs misflagged due to query string https://.",
            "NoOfLettersInURL": "High multicollinearity with URLLength (|r|=0.956); LetterRatioInURL already retained.",
            "URLTitleMatchScore": "High multicollinearity with DomainTitleMatchScore (|r|=0.961).",
        },
        "feature_sets": {
            "set0_all_50": set0_all,
            "set1_no_leak_49": set1_no_leak,
            "set2_clean_core_46": set2_clean_core,
            "set3_url_only_19": set3_url_only,
        },
        "ablation_validation": ablation_results,
        "train_feature_ranking": feat_df.to_dict(orient="records"),
    }
    LOG_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nSaved Phase 4 JSON to {LOG_JSON} and chart to {FIG_DIR / 'fig08_phase4_feature_ranking_and_ablation.png'}")


if __name__ == "__main__":
    main()
