"""Phase 5: Model Development & Hyperparameter/Threshold Tuning (Train & Validation ONLY).

Never loads test.csv.
Trains and tunes Dummy, LogisticRegression, DecisionTree, RandomForest, and HistGradientBoosting
across two tracks:
  - Track A: Set 2 Clean Core (46 features)
  - Track B: Set 3 URL-Only Debiased (19 features)
Optimizes decision thresholds on Validation (val.csv) for Track B to balance Precision & Recall.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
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
from sklearn.tree import DecisionTreeClassifier


ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
P4_JSON = ROOT / "reports" / "logs" / "phase4_feature_selection.json"
OUT_JSON = ROOT / "reports" / "logs" / "phase5_model_development.json"
FIG_DIR = ROOT / "reports" / "figures"
MODEL_DIR = ROOT / "models"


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


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    return {
        "threshold": round(float(threshold), 3),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_phish": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall_phish": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_phish": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
    }


def tune_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    thresholds = np.round(np.arange(0.10, 0.91, 0.02), 2)
    best_f1_t = 0.50
    best_f1 = -1.0
    for t in thresholds:
        f1 = f1_score(y_true, (y_prob >= t).astype(int), zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_f1_t = float(t)

    # Also find highest threshold achieving Recall >= 0.96 (maximizing precision at >=96% recall)
    high_recall_t = None
    for t in sorted(thresholds, reverse=True):
        rec = recall_score(y_true, (y_prob >= t).astype(int), zero_division=0)
        if rec >= 0.96:
            high_recall_t = float(t)
            break

    res = {"best_f1": compute_metrics(y_true, y_prob, best_f1_t)}
    if high_recall_t is not None:
        res["high_recall_96"] = compute_metrics(y_true, y_prob, high_recall_t)
    return res


def run_track(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    cols: list[str],
    track_name: str,
) -> tuple[dict, dict]:
    X_tr = train_df[cols]
    y_tr = train_df["target"].to_numpy()
    X_va = val_df[cols]
    y_va = val_df["target"].to_numpy()

    lr_prep = make_lr_preprocessor(train_df, cols)
    X_tr_scaled = lr_prep.fit_transform(X_tr)
    X_va_scaled = lr_prep.transform(X_va)

    results = {}
    fitted_artifacts = {"lr_preprocessor": lr_prep, "models": {}}

    # 1. Dummy Classifier
    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(X_tr, y_tr)
    p_dum = dummy.predict_proba(X_va)[:, 1]
    results["DummyClassifier"] = {
        "best_params": {"strategy": "most_frequent"},
        "val_default_05": compute_metrics(y_va, p_dum, 0.5),
    }
    fitted_artifacts["models"]["DummyClassifier"] = dummy

    # 2. Logistic Regression
    best_lr, best_lr_cfg, best_lr_score, best_lr_prob = None, None, -1.0, None
    lr_trials = []
    for C in [0.1, 1.0, 10.0]:
        for cw in [None, "balanced"]:
            clf = LogisticRegression(C=C, class_weight=cw, max_iter=1000, random_state=42)
            clf.fit(X_tr_scaled, y_tr)
            p = clf.predict_proba(X_va_scaled)[:, 1]
            m = compute_metrics(y_va, p, 0.5)
            lr_trials.append({"params": {"C": C, "class_weight": cw}, **m})
            if m["pr_auc"] > best_lr_score:
                best_lr_score = m["pr_auc"]
                best_lr = clf
                best_lr_cfg = {"C": C, "class_weight": cw}
                best_lr_prob = p
    results["LogisticRegression"] = {
        "best_params": best_lr_cfg,
        "val_default_05": compute_metrics(y_va, best_lr_prob, 0.5),
        "val_tuned_thresholds": tune_threshold(y_va, best_lr_prob),
        "trials": lr_trials,
    }
    fitted_artifacts["models"]["LogisticRegression"] = best_lr

    # 3. Decision Tree
    best_dt, best_dt_cfg, best_dt_score, best_dt_prob = None, None, -1.0, None
    dt_trials = []
    for md in [6, 10, 14, 18]:
        for msl in [10, 30]:
            for cw in [None, "balanced"]:
                clf = DecisionTreeClassifier(max_depth=md, min_samples_leaf=msl, class_weight=cw, random_state=42)
                clf.fit(X_tr, y_tr)
                p = clf.predict_proba(X_va)[:, 1]
                m = compute_metrics(y_va, p, 0.5)
                dt_trials.append({"params": {"max_depth": md, "min_samples_leaf": msl, "class_weight": cw}, **m})
                if m["pr_auc"] > best_dt_score:
                    best_dt_score = m["pr_auc"]
                    best_dt = clf
                    best_dt_cfg = {"max_depth": md, "min_samples_leaf": msl, "class_weight": cw}
                    best_dt_prob = p
    results["DecisionTree"] = {
        "best_params": best_dt_cfg,
        "val_default_05": compute_metrics(y_va, best_dt_prob, 0.5),
        "val_tuned_thresholds": tune_threshold(y_va, best_dt_prob),
        "trials": dt_trials,
    }
    fitted_artifacts["models"]["DecisionTree"] = best_dt

    # 4. Random Forest (use threading backend to avoid Windows loky/wmic subprocess issues)
    best_rf, best_rf_cfg, best_rf_score, best_rf_prob = None, None, -1.0, None
    rf_trials = []
    with joblib.parallel_backend("threading", n_jobs=4):
        for md in [14, 22, None]:
            for msl in [2, 5]:
                for cw in [None, "balanced_subsample"]:
                    clf = RandomForestClassifier(
                        n_estimators=80,
                        max_depth=md,
                        min_samples_leaf=msl,
                        class_weight=cw,
                        n_jobs=4,
                        random_state=42,
                    )
                    clf.fit(X_tr, y_tr)
                    p = clf.predict_proba(X_va)[:, 1]
                    m = compute_metrics(y_va, p, 0.5)
                    rf_trials.append({"params": {"n_estimators": 80, "max_depth": md, "min_samples_leaf": msl, "class_weight": cw}, **m})
                    if m["pr_auc"] > best_rf_score:
                        best_rf_score = m["pr_auc"]
                        best_rf_cfg = {"n_estimators": 150, "max_depth": md, "min_samples_leaf": msl, "class_weight": cw}
        # Refit best RF with 150 trees
        best_rf = RandomForestClassifier(**best_rf_cfg, n_jobs=4, random_state=42)
        best_rf.fit(X_tr, y_tr)
        best_rf_prob = best_rf.predict_proba(X_va)[:, 1]
    print(f"[{track_name}] RandomForest done. Best={best_rf_cfg}", flush=True)
    results["RandomForest"] = {
        "best_params": best_rf_cfg,
        "val_default_05": compute_metrics(y_va, best_rf_prob, 0.5),
        "val_tuned_thresholds": tune_threshold(y_va, best_rf_prob),
        "trials": rf_trials,
    }
    fitted_artifacts["models"]["RandomForest"] = best_rf

    # 5. HistGradientBoosting (modern gradient boosted trees comparison)
    best_hgb, best_hgb_cfg, best_hgb_score, best_hgb_prob = None, None, -1.0, None
    hgb_trials = []
    for lr_rate in [0.05, 0.1]:
        for mln in [31, 63, 127]:
            clf = HistGradientBoostingClassifier(
                learning_rate=lr_rate,
                max_leaf_nodes=mln,
                min_samples_leaf=30,
                max_iter=150,
                random_state=42,
            )
            clf.fit(X_tr, y_tr)
            p = clf.predict_proba(X_va)[:, 1]
            m = compute_metrics(y_va, p, 0.5)
            hgb_trials.append({"params": {"learning_rate": lr_rate, "max_leaf_nodes": mln, "min_samples_leaf": 30, "max_iter": 150}, **m})
            if m["pr_auc"] > best_hgb_score:
                best_hgb_score = m["pr_auc"]
                best_hgb = clf
                best_hgb_cfg = {"learning_rate": lr_rate, "max_leaf_nodes": mln, "min_samples_leaf": 30, "max_iter": 150}
                best_hgb_prob = p
    print(f"[{track_name}] HistGradientBoosting done. Best={best_hgb_cfg}", flush=True)
    results["HistGradientBoosting"] = {
        "best_params": best_hgb_cfg,
        "val_default_05": compute_metrics(y_va, best_hgb_prob, 0.5),
        "val_tuned_thresholds": tune_threshold(y_va, best_hgb_prob),
        "trials": hgb_trials,
    }
    fitted_artifacts["models"]["HistGradientBoosting"] = best_hgb

    print(f"\n=== {track_name} ({len(cols)} features) Validation Summary ===")
    for m_name, m_res in results.items():
        d05 = m_res["val_default_05"]
        tuned = m_res.get("val_tuned_thresholds", {}).get("best_f1", d05)
        print(
            f"  {m_name:<22} | @0.5: F1={d05['f1_phish']:.4f} P={d05['precision_phish']:.4f} R={d05['recall_phish']:.4f} PR-AUC={d05['pr_auc']:.4f} "
            f"| @bestF1({tuned['threshold']}): F1={tuned['f1_phish']:.4f} P={tuned['precision_phish']:.4f} R={tuned['recall_phish']:.4f}"
        )

    return results, fitted_artifacts


def main() -> None:
    t0 = time.time()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    train_df = pd.read_csv(PROC_DIR / "train.csv", low_memory=False)
    val_df = pd.read_csv(PROC_DIR / "val.csv", low_memory=False)
    manifest = json.loads(P4_JSON.read_text(encoding="utf-8"))

    set2_cols = manifest["feature_sets"]["set2_clean_core_46"]
    set3_cols = manifest["feature_sets"]["set3_url_only_19"]

    res_a, art_a = run_track(train_df, val_df, set2_cols, "Track A: Clean Core")
    res_b, art_b = run_track(train_df, val_df, set3_cols, "Track B: URL-Only Debiased")

    joblib.dump({"track_a_cols": set2_cols, "track_a": art_a, "track_b_cols": set3_cols, "track_b": art_b}, MODEL_DIR / "phase5_models.joblib")

    # Plot Track B model comparison (default 0.5 vs tuned F1 threshold)
    model_names = ["LogisticRegression", "DecisionTree", "RandomForest", "HistGradientBoosting"]
    f1_05 = [res_b[m]["val_default_05"]["f1_phish"] for m in model_names]
    rec_05 = [res_b[m]["val_default_05"]["recall_phish"] for m in model_names]
    f1_opt = [res_b[m]["val_tuned_thresholds"]["best_f1"]["f1_phish"] for m in model_names]
    rec_opt = [res_b[m]["val_tuned_thresholds"]["best_f1"]["recall_phish"] for m in model_names]
    pr_auc = [res_b[m]["val_default_05"]["pr_auc"] for m in model_names]

    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.0))
    x = np.arange(len(model_names))
    w = 0.25
    b1 = axes[0].bar(x - w, f1_05, width=w, label="F1 @ 0.5", color="#63b3ed")
    b2 = axes[0].bar(x, f1_opt, width=w, label="F1 @ Tuned Threshold", color="#2b6cb0")
    b3 = axes[0].bar(x + w, pr_auc, width=w, label="PR-AUC", color="#2f855a")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Logistic\nRegression", "Decision\nTree", "Random\nForest", "HistGradient\nBoosting"])
    axes[0].set_ylim(0.88, 1.02)
    axes[0].set_ylabel("Validation Score")
    axes[0].set_title("Track B (19 URL-Only Features): F1 & PR-AUC")
    axes[0].legend(fontsize=8.5, loc="lower right")
    for bar in list(b1) + list(b2) + list(b3):
        h = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width() / 2, h + 0.002, f"{h:.3f}", ha="center", va="bottom", fontsize=7.5)

    p_05 = [res_b[m]["val_default_05"]["precision_phish"] for m in model_names]
    p_opt = [res_b[m]["val_tuned_thresholds"]["best_f1"]["precision_phish"] for m in model_names]
    b4 = axes[1].bar(x - 0.18, rec_05, width=0.18, label="Recall @ 0.5", color="#feb2b2")
    b5 = axes[1].bar(x, rec_opt, width=0.18, label="Recall @ Tuned", color="#c53030")
    b6 = axes[1].bar(x + 0.18, p_opt, width=0.18, label="Precision @ Tuned", color="#dd6b20")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Logistic\nRegression", "Decision\nTree", "Random\nForest", "HistGradient\nBoosting"])
    axes[1].set_ylim(0.85, 1.02)
    axes[1].set_ylabel("Validation Score")
    axes[1].set_title("Track B (19 URL-Only Features): Precision-Recall Gain")
    axes[1].legend(fontsize=8.5, loc="lower right")
    for bar in list(b4) + list(b5) + list(b6):
        h = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 0.002, f"{h:.3f}", ha="center", va="bottom", fontsize=7.5)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig09_phase5_validation_comparison.png")
    plt.close(fig)

    payload = {
        "elapsed_seconds": round(time.time() - t0, 2),
        "track_a_clean_core_46": res_a,
        "track_b_url_only_19": res_b,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nCompleted Phase 5 in {payload['elapsed_seconds']}s. Saved {OUT_JSON}")


if __name__ == "__main__":
    main()
