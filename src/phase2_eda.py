"""Phase 2: Exploratory Data Analysis & Data Visualization for PhiUSIIL Dataset.

Produces quantitative EDA tables (reports/logs/phase2_eda_summary.json) and
6 focused, publication-ready figures in reports/figures/.
Does NOT modify raw data, perform cleaning/splitting, or train models.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "PhiUSIIL_Phishing_URL_Dataset.csv"
FIG_DIR = ROOT / "reports" / "figures"
LOG_JSON = ROOT / "reports" / "logs" / "phase2_eda_summary.json"

plt.rcParams.update({
    "figure.dpi": 140,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.size": 10,
})

COLOR_LEGIT = "#2b6cb0"   # blue
COLOR_PHISH = "#c53030"   # red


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
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    LOG_JSON.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW_CSV, low_memory=False)
    y = df["label"].to_numpy()
    legit_mask = y == 1
    phish_mask = y == 0

    # --- Auxiliary diagnostic columns (read-only in memory) ---
    url_str = df["URL"].astype(str)
    scheme = url_str.str.extract(r"^(https?)://", flags=re.I)[0].str.lower()
    has_www = url_str.str.contains(r"^https?://www\.", case=False, regex=True)
    has_path = url_str.map(lambda u: urlparse(u).path.strip("/") != "")
    etld1 = df["Domain"].map(approx_etld1)

    # Check discrepancy between URL scheme and IsHTTPS
    is_https_url = (scheme == "https").astype(int)
    https_mismatch = int((is_https_url != df["IsHTTPS"]).sum())
    https_mismatch_phish_http_flag1 = int(((scheme == "http") & (df["IsHTTPS"] == 1)).sum())
    https_mismatch_https_flag0 = int(((scheme == "https") & (df["IsHTTPS"] == 0)).sum())
    print(
        f"IsHTTPS vs URL scheme mismatch: total={https_mismatch}, "
        f"http_url_with_IsHTTPS=1: {https_mismatch_phish_http_flag1}, "
        f"https_url_with_IsHTTPS=0: {https_mismatch_https_flag0}"
    )

    # --- FIGURE 1: Class balance & Collection Artifacts ---
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))

    counts = [int(legit_mask.sum()), int(phish_mask.sum())]
    bars = axes[0].bar(["Legitimate (label=1)", "Phishing (label=0)"], counts, color=[COLOR_LEGIT, COLOR_PHISH], width=0.55)
    axes[0].set_title("Class Distribution in Raw Dataset (N = 235,795)")
    axes[0].set_ylabel("Number of URLs")
    axes[0].set_ylim(0, max(counts) * 1.15)
    for bar, cnt in zip(bars, counts):
        axes[0].text(bar.get_x() + bar.get_width() / 2, cnt + 2500, f"{cnt:,}\n({cnt/len(df)*100:.2f}%)", ha="center", va="bottom", fontweight="bold")

    artifact_labels = [
        "Starts with\nhttps://www.",
        "Has URL\npath",
        "IsHTTPS\n== 1",
        "URLSimilarity\nIndex == 100",
        "LineOfCode\n<= 5",
        "LineOfCode\n>= 102",
    ]
    legit_rates = [
        float((url_str[legit_mask].str.startswith("https://www.")).mean() * 100),
        float(has_path[legit_mask].mean() * 100),
        float(df.loc[legit_mask, "IsHTTPS"].mean() * 100),
        float((df.loc[legit_mask, "URLSimilarityIndex"] == 100).mean() * 100),
        float((df.loc[legit_mask, "LineOfCode"] <= 5).mean() * 100),
        float((df.loc[legit_mask, "LineOfCode"] >= 102).mean() * 100),
    ]
    phish_rates = [
        float((url_str[phish_mask].str.startswith("https://www.")).mean() * 100),
        float(has_path[phish_mask].mean() * 100),
        float(df.loc[phish_mask, "IsHTTPS"].mean() * 100),
        float((df.loc[phish_mask, "URLSimilarityIndex"] == 100).mean() * 100),
        float((df.loc[phish_mask, "LineOfCode"] <= 5).mean() * 100),
        float((df.loc[phish_mask, "LineOfCode"] >= 102).mean() * 100),
    ]
    x = np.arange(len(artifact_labels))
    w = 0.36
    b1 = axes[1].bar(x - w / 2, legit_rates, width=w, label="Legitimate (1)", color=COLOR_LEGIT)
    b2 = axes[1].bar(x + w / 2, phish_rates, width=w, label="Phishing (0)", color=COLOR_PHISH)
    axes[1].set_title("Collection & Leakage Artifact Rates by Class (%)")
    axes[1].set_ylabel("Percentage within class (%)")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(artifact_labels, fontsize=8.5, rotation=15, ha="right")
    axes[1].set_ylim(0, 114)
    axes[1].legend(frameon=True)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.5)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig01_class_and_collection_bias.png")
    plt.close(fig)

    # --- FIGURE 2: URL Lexical & Domain Features (Full vs No-Path/HTTPS-like check) ---
    url_feats = [
        ("URLLength", "URL Length (chars)", (0, 120)),
        ("DomainLength", "Domain Length (chars)", (0, 60)),
        ("NoOfSubDomain", "Number of Subdomains", (0, 6)),
        ("NoOfOtherSpecialCharsInURL", "Other Special Chars in URL", (0, 15)),
        ("CharContinuationRate", "Char Continuation Rate", (0, 1.05)),
        ("URLCharProb", "URL Character Probability", (0, 0.11)),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(14, 8))
    for ax, (col, xlabel, xlim) in zip(axes.flat, url_feats):
        v1 = df.loc[legit_mask, col].clip(xlim[0], xlim[1])
        v0 = df.loc[phish_mask, col].clip(xlim[0], xlim[1])
        bins = np.linspace(xlim[0], xlim[1], 31) if col not in {"NoOfSubDomain", "NoOfOtherSpecialCharsInURL"} else np.arange(xlim[0], xlim[1] + 1.5) - 0.5
        ax.hist(v1, bins=bins, density=True, alpha=0.55, color=COLOR_LEGIT, label="Legitimate (1)")
        ax.hist(v0, bins=bins, density=True, alpha=0.55, color=COLOR_PHISH, label="Phishing (0)")
        ax.set_title(f"{col} (med: L={df.loc[legit_mask, col].median():.3g}, P={df.loc[phish_mask, col].median():.3g})")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Density")
        ax.legend(fontsize=8)
    fig.suptitle("URL & Domain Feature Distributions: Legitimate vs Phishing (Clipped at Right Tail)", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(FIG_DIR / "fig02_url_lexical_comparison.png")
    plt.close(fig)

    # --- FIGURE 3: HTML Content & Live-Page Subset (LineOfCode >= 102) ---
    live_phish = phish_mask & (df["LineOfCode"] >= 102)
    live_phish_count = int(live_phish.sum())
    live_phish_pct = live_phish_count / int(phish_mask.sum()) * 100
    print(f"Phishing with LineOfCode >= 102: {live_phish_count:,} / {int(phish_mask.sum()):,} ({live_phish_pct:.2f}%)")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8))

    # Panel A: log10(LineOfCode)
    loc_1 = np.log10(df.loc[legit_mask, "LineOfCode"].clip(lower=1))
    loc_0 = np.log10(df.loc[phish_mask, "LineOfCode"].clip(lower=1))
    bins_loc = np.linspace(0, 5.5, 45)
    axes[0].hist(loc_1, bins=bins_loc, density=True, alpha=0.6, color=COLOR_LEGIT, label="Legitimate (min=102)")
    axes[0].hist(loc_0, bins=bins_loc, density=True, alpha=0.6, color=COLOR_PHISH, label="Phishing (26.1% = 2)")
    axes[0].axvline(np.log10(102), color="black", linestyle="--", linewidth=1.2, label="Legit min = 102")
    axes[0].set_title("log10(LineOfCode) by Class")
    axes[0].set_xlabel("log10(LineOfCode)")
    axes[0].set_ylabel("Density")
    axes[0].legend(fontsize=8)

    # Panel B: Single-feature AUC All Rows vs Live Subset (LineOfCode >= 102)
    html_feats = ["LineOfCode", "NoOfExternalRef", "NoOfImage", "NoOfSelfRef", "NoOfJS", "NoOfCSS", "HasSocialNet", "HasCopyrightInfo", "HasDescription", "HasPasswordField"]
    auc_all = []
    auc_live = []
    live_mask_both = legit_mask | live_phish
    y_live = df.loc[live_mask_both, "label"].to_numpy()
    for c in html_feats:
        a_all = roc_auc_score(y, df[c])
        a_all = max(a_all, 1.0 - a_all)
        a_lv = roc_auc_score(y_live, df.loc[live_mask_both, c])
        a_lv = max(a_lv, 1.0 - a_lv)
        auc_all.append(a_all)
        auc_live.append(a_lv)

    y_pos = np.arange(len(html_feats))
    axes[1].barh(y_pos - 0.18, auc_all, height=0.35, color="#4a5568", label="All rows (N=235,795)")
    axes[1].barh(y_pos + 0.18, auc_live, height=0.35, color="#dd6b20", label=f"LineOfCode>=102 (Phish n={live_phish_count:,})")
    axes[1].set_yticks(y_pos)
    axes[1].set_yticklabels(html_feats, fontsize=8.5)
    axes[1].invert_yaxis()
    axes[1].set_xlim(0.45, 1.05)
    axes[1].set_xlabel("Single-Feature ROC-AUC")
    axes[1].set_title("HTML Feature AUC: Full vs Live Subset")
    axes[1].legend(fontsize=8, loc="lower right")

    # Panel C: Binary HTML signal rates in Legitimate vs All Phish vs Live Phish
    bin_sigs = ["HasSocialNet", "HasCopyrightInfo", "HasDescription", "HasSubmitButton", "HasPasswordField", "HasExternalFormSubmit"]
    r_leg = [df.loc[legit_mask, c].mean() * 100 for c in bin_sigs]
    r_ph_all = [df.loc[phish_mask, c].mean() * 100 for c in bin_sigs]
    r_ph_live = [df.loc[live_phish, c].mean() * 100 for c in bin_sigs]
    xb = np.arange(len(bin_sigs))
    axes[2].bar(xb - 0.25, r_leg, width=0.25, color=COLOR_LEGIT, label="Legitimate")
    axes[2].bar(xb, r_ph_all, width=0.25, color=COLOR_PHISH, label="Phishing (All)")
    axes[2].bar(xb + 0.25, r_ph_live, width=0.25, color="#ed8936", label="Phishing (LOC>=102)")
    axes[2].set_xticks(xb)
    axes[2].set_xticklabels([c.replace("Has", "").replace("ExternalFormSubmit", "ExtSubmit") for c in bin_sigs], rotation=25, ha="right", fontsize=8.5)
    axes[2].set_ylabel("Positive Rate (%)")
    axes[2].set_title("HTML Binary Indicators: Full vs Live Phishing")
    axes[2].legend(fontsize=8)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig03_html_content_and_live_subset.png")
    plt.close(fig)

    # --- FIGURE 4: URLSimilarityIndex Leakage & Derived Features ---
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6))

    # URLSimilarityIndex
    bins_sim = np.linspace(0, 100, 41)
    axes[0].hist(df.loc[legit_mask, "URLSimilarityIndex"], bins=bins_sim, density=True, alpha=0.65, color=COLOR_LEGIT, label="Legitimate (100% = 100.0)")
    axes[0].hist(df.loc[phish_mask, "URLSimilarityIndex"], bins=bins_sim, density=True, alpha=0.65, color=COLOR_PHISH, label="Phishing (0.78% = 100.0)")
    axes[0].set_title("URLSimilarityIndex (Single AUC = 0.9961)")
    axes[0].set_xlabel("URLSimilarityIndex")
    axes[0].set_ylabel("Density")
    axes[0].legend(fontsize=8)

    # URLTitleMatchScore
    bins_title = np.linspace(0, 100, 26)
    axes[1].hist(df.loc[legit_mask, "URLTitleMatchScore"], bins=bins_title, density=True, alpha=0.6, color=COLOR_LEGIT, label="Legitimate")
    axes[1].hist(df.loc[phish_mask, "URLTitleMatchScore"], bins=bins_title, density=True, alpha=0.6, color=COLOR_PHISH, label="Phishing")
    axes[1].set_title("URLTitleMatchScore Distribution")
    axes[1].set_xlabel("URLTitleMatchScore")
    axes[1].set_ylabel("Density")
    axes[1].legend(fontsize=8)

    # TLDLegitimateProb
    bins_tld = np.linspace(0, 0.55, 28)
    axes[2].hist(df.loc[legit_mask, "TLDLegitimateProb"], bins=bins_tld, density=True, alpha=0.6, color=COLOR_LEGIT, label="Legitimate")
    axes[2].hist(df.loc[phish_mask, "TLDLegitimateProb"], bins=bins_tld, density=True, alpha=0.6, color=COLOR_PHISH, label="Phishing")
    axes[2].set_title("TLDLegitimateProb Distribution")
    axes[2].set_xlabel("TLDLegitimateProb")
    axes[2].set_ylabel("Density")
    axes[2].legend(fontsize=8)

    fig.suptitle("Derived & Similarity Features: Label Leakage vs Partial Signal", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(FIG_DIR / "fig04_leakage_and_derived_features.png")
    plt.close(fig)

    # --- FIGURE 5: Correlation Matrix across Key Numeric Features ---
    corr_cols = [
        "label",
        "URLSimilarityIndex",
        "IsHTTPS",
        "HasSocialNet",
        "HasCopyrightInfo",
        "HasDescription",
        "LineOfCode",
        "NoOfExternalRef",
        "NoOfSelfRef",
        "NoOfImage",
        "NoOfJS",
        "NoOfCSS",
        "DomainTitleMatchScore",
        "URLTitleMatchScore",
        "URLLength",
        "NoOfLettersInURL",
        "NoOfOtherSpecialCharsInURL",
        "SpacialCharRatioInURL",
        "TLDLegitimateProb",
        "URLCharProb",
    ]
    corr_mat = df[corr_cols].corr()
    fig, ax = plt.subplots(figsize=(11.5, 9.5))
    im = ax.imshow(corr_mat.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(np.arange(len(corr_cols)))
    ax.set_yticks(np.arange(len(corr_cols)))
    ax.set_xticklabels(corr_cols, rotation=45, ha="right", fontsize=8.5)
    ax.set_yticklabels(corr_cols, fontsize=8.5)
    ax.set_title("Pearson Correlation Matrix (Selected Numeric Features + Target Label)", fontsize=12, fontweight="bold")
    for i in range(len(corr_cols)):
        for j in range(len(corr_cols)):
            val = corr_mat.iloc[i, j]
            txt_color = "white" if abs(val) > 0.55 else "black"
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", color=txt_color, fontsize=6.5)
    fig.colorbar(im, ax=ax, fraction=0.042, pad=0.03)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig05_correlation_heatmap.png")
    plt.close(fig)

    # --- FIGURE 6: Outliers & Domain Concentration (eTLD+1 & Top TLDs) ---
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))

    # Top 12 eTLD+1 domains
    top_etld = etld1.value_counts().head(12)
    top_names = top_etld.index.tolist()
    top_vals = top_etld.values.tolist()
    top_legit_rates = [float(df.loc[etld1 == d, "label"].mean()) for d in top_names]
    colors_dom = [COLOR_LEGIT if r > 0.5 else COLOR_PHISH for r in top_legit_rates]
    y_d = np.arange(len(top_names))
    axes[0].barh(y_d, top_vals, color=colors_dom)
    axes[0].set_yticks(y_d)
    axes[0].set_yticklabels(top_names, fontsize=9)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Number of URLs in Dataset")
    axes[0].set_title("Top 12 eTLD+1 Domains (All 100% Phishing Free Hosts)")
    for i, (v, lr) in enumerate(zip(top_vals, top_legit_rates)):
        axes[0].text(v + 60, i, f"{v:,} (legit={lr:.0%})", va="center", fontsize=8)
    axes[0].set_xlim(0, max(top_vals) * 1.28)

    # Outlier boxplots (log1p scale) for heavy-tailed features
    outlier_cols = ["URLLength", "LargestLineLength", "LineOfCode", "NoOfImage", "NoOfExternalRef", "NoOfPopup"]
    box_data_legit = [np.log1p(df.loc[legit_mask, c].to_numpy()) for c in outlier_cols]
    box_data_phish = [np.log1p(df.loc[phish_mask, c].to_numpy()) for c in outlier_cols]
    pos = np.arange(len(outlier_cols))
    bp1 = axes[1].boxplot(box_data_legit, positions=pos - 0.18, widths=0.3, patch_artist=True, showfliers=True, flierprops={"markersize": 2, "alpha": 0.3})
    bp2 = axes[1].boxplot(box_data_phish, positions=pos + 0.18, widths=0.3, patch_artist=True, showfliers=True, flierprops={"markersize": 2, "alpha": 0.3})
    for patch in bp1["boxes"]:
        patch.set_facecolor(COLOR_LEGIT)
        patch.set_alpha(0.65)
    for patch in bp2["boxes"]:
        patch.set_facecolor(COLOR_PHISH)
        patch.set_alpha(0.65)
    axes[1].set_xticks(pos)
    axes[1].set_xticklabels(outlier_cols, rotation=25, ha="right", fontsize=8.5)
    axes[1].set_ylabel("log1p(value)")
    axes[1].set_title("Heavy-Tailed Distributions & Outliers (log1p scale)")
    axes[1].legend([bp1["boxes"][0], bp2["boxes"][0]], ["Legitimate (1)", "Phishing (0)"], fontsize=8.5)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig06_outliers_and_domain_concentration.png")
    plt.close(fig)

    # --- Quantitative summary JSON for exact reporting ---
    # Also compute single-feature AUCs for non-leakage URL-only features on normalized URLs / full set
    summary_stats = {}
    all_num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c != "label"]
    for c in all_num_cols:
        a_all = roc_auc_score(y, df[c])
        a_lv = roc_auc_score(y_live, df.loc[live_mask_both, c])
        summary_stats[c] = {
            "auc_all": round(float(max(a_all, 1 - a_all)), 4),
            "auc_live_loc102": round(float(max(a_lv, 1 - a_lv)), 4),
            "legit_mean": round(float(df.loc[legit_mask, c].mean()), 4),
            "phish_mean": round(float(df.loc[phish_mask, c].mean()), 4),
            "legit_p99": round(float(df.loc[legit_mask, c].quantile(0.99)), 4),
            "phish_p99": round(float(df.loc[phish_mask, c].quantile(0.99)), 4),
            "max": round(float(df[c].max()), 4),
        }

    # Check high-correlation pairs (|r| >= 0.85)
    full_corr = df[all_num_cols].corr().abs()
    high_corr_pairs = []
    for i, c1 in enumerate(all_num_cols):
        for c2 in all_num_cols[i + 1 :]:
            val = float(full_corr.loc[c1, c2])
            if val >= 0.85:
                high_corr_pairs.append({"f1": c1, "f2": c2, "abs_corr": round(val, 4)})
    high_corr_pairs.sort(key=lambda d: d["abs_corr"], reverse=True)

    # Top TLDs by class
    top_tlds_legit = df.loc[legit_mask, "TLD"].value_counts().head(8).to_dict()
    top_tlds_phish = df.loc[phish_mask, "TLD"].value_counts().head(8).to_dict()

    out_payload = {
        "https_mismatch_total": https_mismatch,
        "https_mismatch_http_url_with_IsHTTPS_1": https_mismatch_phish_http_flag1,
        "https_mismatch_https_url_with_IsHTTPS_0": https_mismatch_https_flag0,
        "phishing_live_loc102_count": live_phish_count,
        "phishing_live_loc102_pct": round(live_phish_pct, 2),
        "high_corr_pairs_ge_085": high_corr_pairs,
        "top_tlds_legit": top_tlds_legit,
        "top_tlds_phish": top_tlds_phish,
        "feature_stats": summary_stats,
    }
    LOG_JSON.write_text(json.dumps(out_payload, indent=2), encoding="utf-8")
    print(f"Saved 6 figures to {FIG_DIR} and summary JSON to {LOG_JSON}")
    print("High-correlation pairs (|r| >= 0.85):", high_corr_pairs)


if __name__ == "__main__":
    main()
