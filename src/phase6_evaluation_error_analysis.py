"""Phase 6: Final Test Evaluation, Permutation Importance & Error Analysis.

Unlocks data/processed/test.csv ONCE using the exact models and
Validation-selected thresholds saved in Phase 5.
Produces:
  - reports/logs/phase6_test_evaluation.json
  - reports/figures/fig10_phase6_test_roc_pr_and_cm.png
  - reports/figures/fig11_phase6_feature_importance_and_errors.png
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "PhiUSIIL_Phishing_URL_Dataset.csv"
PROC_DIR = ROOT / "data" / "processed"
P5_JSON = ROOT / "reports" / "logs" / "phase5_model_development.json"
OUT_JSON = ROOT / "reports" / "logs" / "phase6_test_evaluation.json"
FIG_DIR = ROOT / "reports" / "figures"
MODEL_BUNDLE = ROOT / "models" / "phase5_models.joblib"

plt.rcParams.update({
    "figure.dpi": 140,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.size": 10,
})


def normalize_url(url: str) -> str:
    s = str(url).strip().lower()
    s = re.sub(r"^https?://", "", s)
    s = re.sub(r"^www\.", "", s)
    return s.rstrip("/")


def eval_predictions(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    return {
        "threshold": round(float(threshold), 3),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_phish": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall_phish": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_phish": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def evaluate_track(
    test_df: pd.DataFrame,
    cols: list[str],
    artifacts: dict,
    p5_track_res: dict,
) -> tuple[dict, dict]:
    y_te = test_df["target"].to_numpy()
    X_te = test_df[cols]
    X_te_scaled = artifacts["lr_preprocessor"].transform(X_te)

    track_metrics = {}
    probs = {}

    for m_name, model in artifacts["models"].items():
        if m_name == "LogisticRegression":
            p = model.predict_proba(X_te_scaled)[:, 1]
        else:
            p = model.predict_proba(X_te)[:, 1]
        probs[m_name] = p

        m_entry = {"test_at_05": eval_predictions(y_te, p, 0.5)}
        tuned = p5_track_res[m_name].get("val_tuned_thresholds", {})
        if "best_f1" in tuned:
            t_f1 = tuned["best_f1"]["threshold"]
            m_entry["test_at_val_best_f1"] = eval_predictions(y_te, p, t_f1)
        if "high_recall_96" in tuned:
            t_hr = tuned["high_recall_96"]["threshold"]
            m_entry["test_at_val_high_recall_96"] = eval_predictions(y_te, p, t_hr)
        track_metrics[m_name] = m_entry

    return track_metrics, probs


def plot_cm(ax, tn: int, fp: int, fn: int, tp: int, title: str) -> None:
    mat = np.array([[tn, fp], [fn, tp]])
    ax.imshow(mat, cmap="Blues")
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["Pred Legit (0)", "Pred Phish (1)"])
    ax.set_yticklabels(["True Legit (0)", "True Phish (1)"])
    ax.set_title(title, fontsize=10.5, fontweight="bold")
    ax.grid(False)
    tot = mat.sum()
    for i in range(2):
        for j in range(2):
            v = mat[i, j]
            color = "white" if v > mat.max() * 0.5 else "black"
            ax.text(j, i, f"{v:,}\n({v/tot*100:.2f}%)", ha="center", va="center", color=color, fontsize=9.5, fontweight="bold")


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

    test_df = pd.read_csv(PROC_DIR / "test.csv", low_memory=False)
    bundle = joblib.load(MODEL_BUNDLE)
    p5 = json.loads(P5_JSON.read_text(encoding="utf-8"))

    res_a, _ = evaluate_track(test_df, bundle["track_a_cols"], bundle["track_a"], p5["track_a_clean_core_46"])
    res_b, probs_b = evaluate_track(test_df, bundle["track_b_cols"], bundle["track_b"], p5["track_b_url_only_19"])

    print("=== Track A (46 Clean Core) Test Results ===")
    for k, v in res_a.items():
        m = v.get("test_at_val_best_f1", v["test_at_05"])
        print(f"  {k:<22} @t={m['threshold']}: Acc={m['accuracy']:.4f} P={m['precision_phish']:.4f} R={m['recall_phish']:.4f} F1={m['f1_phish']:.4f} PR-AUC={m['pr_auc']:.4f} (FP={m['fp']}, FN={m['fn']})")

    print("\n=== Track B (19 URL-Only Debiased) Test Results ===")
    for k, v in res_b.items():
        m = v.get("test_at_val_best_f1", v["test_at_05"])
        print(f"  {k:<22} @t={m['threshold']}: Acc={m['accuracy']:.4f} P={m['precision_phish']:.4f} R={m['recall_phish']:.4f} F1={m['f1_phish']:.4f} PR-AUC={m['pr_auc']:.4f} (FP={m['fp']}, FN={m['fn']})")

    # --- Figure 10: PR Curve, ROC Curve & Confusion Matrices for Track B ---
    y_te = test_df["target"].to_numpy()
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 10.2))
    model_order = ["LogisticRegression", "DecisionTree", "RandomForest", "HistGradientBoosting"]
    colors = ["#805ad5", "#dd6b20", "#2b6cb0", "#c53030"]

    # PR Curve
    for m_name, col in zip(model_order, colors):
        prec, rec, _ = precision_recall_curve(y_te, probs_b[m_name])
        ap = res_b[m_name]["test_at_05"]["pr_auc"]
        axes[0, 0].plot(rec, prec, color=col, linewidth=2.0, label=f"{m_name} (PR-AUC={ap:.4f})")
    axes[0, 0].axhline(y_te.mean(), color="gray", linestyle="--", linewidth=1.1, label=f"No-Skill Baseline ({y_te.mean():.4f})")
    axes[0, 0].set_title("Track B (URL-Only) Test Precision-Recall Curve", fontweight="bold")
    axes[0, 0].set_xlabel("Recall (Phishing)")
    axes[0, 0].set_ylabel("Precision (Phishing)")
    axes[0, 0].set_xlim(0.0, 1.02)
    axes[0, 0].set_ylim(0.40, 1.02)
    axes[0, 0].legend(fontsize=8.5, loc="lower left")

    # ROC Curve
    for m_name, col in zip(model_order, colors):
        fpr, tpr, _ = roc_curve(y_te, probs_b[m_name])
        auc = res_b[m_name]["test_at_05"]["roc_auc"]
        axes[0, 1].plot(fpr, tpr, color=col, linewidth=2.0, label=f"{m_name} (ROC-AUC={auc:.4f})")
    axes[0, 1].plot([0, 1], [0, 1], color="gray", linestyle="--", linewidth=1.1, label="Random (0.5000)")
    axes[0, 1].set_title("Track B (URL-Only) Test ROC Curve", fontweight="bold")
    axes[0, 1].set_xlabel("False Positive Rate")
    axes[0, 1].set_ylabel("True Positive Rate (Recall)")
    axes[0, 1].legend(fontsize=8.5, loc="lower right")

    # Confusion Matrices: HistGradientBoosting vs LogisticRegression (at Val-tuned F1 threshold)
    m_hgb = res_b["HistGradientBoosting"]["test_at_val_best_f1"]
    plot_cm(
        axes[1, 0],
        m_hgb["tn"], m_hgb["fp"], m_hgb["fn"], m_hgb["tp"],
        f"HistGradientBoosting Test CM (t={m_hgb['threshold']}, F1={m_hgb['f1_phish']:.4f})",
    )
    m_lr = res_b["LogisticRegression"]["test_at_val_best_f1"]
    plot_cm(
        axes[1, 1],
        m_lr["tn"], m_lr["fp"], m_lr["fn"], m_lr["tp"],
        f"LogisticRegression Test CM (t={m_lr['threshold']}, F1={m_lr['f1_phish']:.4f})",
    )

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig10_phase6_test_roc_pr_and_cm.png")
    plt.close(fig)

    # --- Permutation Importance on Test for Track B HistGradientBoosting ---
    cols_b = bundle["track_b_cols"]
    hgb_b = bundle["track_b"]["models"]["HistGradientBoosting"]
    perm = permutation_importance(
        hgb_b,
        test_df[cols_b],
        y_te,
        scoring="average_precision",
        n_repeats=5,
        random_state=42,
    )
    imp_df = pd.DataFrame({
        "feature": cols_b,
        "importance_mean": perm.importances_mean,
        "importance_std": perm.importances_std,
    }).sort_values("importance_mean", ascending=False).reset_index(drop=True)

    # --- Error Analysis on Track B HistGradientBoosting & RandomForest ---
    raw_df = pd.read_csv(RAW_CSV, usecols=["URL", "Domain", "TLD", "LineOfCode", "IsHTTPS", "label"])
    raw_df["url_norm"] = raw_df["URL"].map(normalize_url)
    # Deduplicate raw_df cleanly on url_norm matching test_df
    raw_lookup = raw_df.drop_duplicates("url_norm", keep="first")[["url_norm", "URL", "Domain", "TLD", "LineOfCode"]]
    err_df = test_df[["url_norm", "etld1", "target"] + cols_b].merge(raw_lookup, on="url_norm", how="left")
    err_df["prob_hgb"] = probs_b["HistGradientBoosting"]
    err_df["pred_hgb"] = (err_df["prob_hgb"] >= m_hgb["threshold"]).astype(int)
    err_df["prob_rf"] = probs_b["RandomForest"]
    m_rf = res_b["RandomForest"]["test_at_val_best_f1"]
    err_df["pred_rf"] = (err_df["prob_rf"] >= m_rf["threshold"]).astype(int)

    err_df["has_https_www"] = err_df["URL"].astype(str).str.startswith("https://www.")
    err_df["has_path"] = err_df["URL"].astype(str).map(lambda u: urlparse(u).path.strip("/") != "")
    err_df["live_loc102"] = err_df["LineOfCode"] >= 102

    def group_profile(mask: pd.Series) -> dict:
        sub = err_df.loc[mask]
        if len(sub) == 0:
            return {"count": 0}
        return {
            "count": int(len(sub)),
            "pct_https_www": round(float(sub["has_https_www"].mean() * 100), 2),
            "pct_has_path": round(float(sub["has_path"].mean() * 100), 2),
            "pct_live_loc102": round(float(sub["live_loc102"].mean() * 100), 2),
            "median_url_len": float(sub["URLLength"].median()),
            "median_char_cont": round(float(sub["CharContinuationRate"].median()), 4),
            "median_special_ratio": round(float(sub["SpacialCharRatioInURL"].median()), 4),
            "top_etld1": sub["etld1"].value_counts().head(5).to_dict(),
        }

    fn_hgb_mask = (err_df["target"] == 1) & (err_df["pred_hgb"] == 0)
    fp_hgb_mask = (err_df["target"] == 0) & (err_df["pred_hgb"] == 1)
    tp_hgb_mask = (err_df["target"] == 1) & (err_df["pred_hgb"] == 1)
    tn_hgb_mask = (err_df["target"] == 0) & (err_df["pred_hgb"] == 0)

    fn_rf_mask = (err_df["target"] == 1) & (err_df["pred_rf"] == 0)
    fp_rf_mask = (err_df["target"] == 0) & (err_df["pred_rf"] == 1)

    error_profiles = {
        "HGB_TP": group_profile(tp_hgb_mask),
        "HGB_FN_missed_phish": group_profile(fn_hgb_mask),
        "HGB_TN": group_profile(tn_hgb_mask),
        "HGB_FP_false_alarm": group_profile(fp_hgb_mask),
        "RF_FN_missed_phish": group_profile(fn_rf_mask),
        "RF_FP_false_alarm": group_profile(fp_rf_mask),
        "HGB_FN_examples": err_df.loc[fn_hgb_mask, ["URL", "etld1", "URLLength", "NoOfSubDomain", "CharContinuationRate", "URLCharProb", "LineOfCode", "prob_hgb"]].head(8).to_dict(orient="records"),
        "HGB_FP_examples": err_df.loc[fp_hgb_mask, ["URL", "etld1", "URLLength", "NoOfSubDomain", "CharContinuationRate", "URLCharProb", "LineOfCode", "prob_hgb"]].head(8).to_dict(orient="records"),
    }

    # --- Figure 11: Permutation Importance + Error Analysis Comparison ---
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.6))

    top_imp = imp_df.head(15).iloc[::-1]
    axes[0].barh(top_imp["feature"], top_imp["importance_mean"], xerr=top_imp["importance_std"], color="#2b6cb0", alpha=0.85)
    axes[0].set_title("Track B HistGradientBoosting: Permutation Importance (Test PR-AUC Drop)", fontsize=10.5, fontweight="bold")
    axes[0].set_xlabel("Mean Decrease in PR-AUC (5 repeats)")

    # Error analysis bar chart: % with https://www. and % with URL path across TP / FN / TN / FP
    groups = ["HGB_TP", "HGB_FN_missed_phish", "HGB_TN", "HGB_FP_false_alarm"]
    g_labels = [
        f"True Phish\n(TP, n={error_profiles['HGB_TP']['count']:,})",
        f"Missed Phish\n(FN, n={error_profiles['HGB_FN_missed_phish']['count']:,})",
        f"True Legit\n(TN, n={error_profiles['HGB_TN']['count']:,})",
        f"False Alarm\n(FP, n={error_profiles['HGB_FP_false_alarm']['count']:,})",
    ]
    pct_www = [error_profiles[g].get("pct_https_www", 0) for g in groups]
    pct_path = [error_profiles[g].get("pct_has_path", 0) for g in groups]
    pct_live = [error_profiles[g].get("pct_live_loc102", 0) for g in groups]

    xg = np.arange(len(groups))
    wg = 0.25
    b1 = axes[1].bar(xg - wg, pct_www, width=wg, label="Starts with https://www.", color="#2b6cb0")
    b2 = axes[1].bar(xg, pct_path, width=wg, label="Has non-empty URL path", color="#dd6b20")
    b3 = axes[1].bar(xg + wg, pct_live, width=wg, label="LineOfCode >= 102", color="#2f855a")
    axes[1].set_xticks(xg)
    axes[1].set_xticklabels(g_labels, fontsize=8.5)
    axes[1].set_ylim(0, 132)
    axes[1].set_ylabel("Percentage within Group (%)")
    axes[1].set_title("Error Analysis: Structural Profile of HGB Mistakes (Track B)", fontsize=10.5, fontweight="bold")
    axes[1].legend(fontsize=8, loc="upper left", ncol=3, frameon=True)
    for bar in list(b1) + list(b2) + list(b3):
        h = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.5)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig11_phase6_feature_importance_and_errors.png")
    plt.close(fig)

    out = {
        "test_rows": len(test_df),
        "test_unique_etld1": int(test_df["etld1"].nunique()),
        "track_a_clean_core_46": res_a,
        "track_b_url_only_19": res_b,
        "track_b_hgb_permutation_importance": imp_df.to_dict(orient="records"),
        "track_b_error_analysis": error_profiles,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\nSaved Phase 6 evaluation JSON and figures.")


if __name__ == "__main__":
    main()
