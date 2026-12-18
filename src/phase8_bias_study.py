"""Controlled ablations and SQL diagnostics on the frozen Phase 3 split."""
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits

from phase3_cleaning_split import RAW_CSV, PROC_DIR, ROOT, normalize_url
from phase5_modeling import tune_threshold
from case_recommendations import evaluate_recommendations

SQL = ROOT / "sql"
LOG = ROOT / "reports" / "logs"
DB = PROC_DIR / "phiusiil.sqlite"
CONFIG = dict(learning_rate=0.1, max_leaf_nodes=63, min_samples_leaf=30,
              max_iter=150, random_state=42)


def query(name):
    return (SQL / f"{name}.sql").read_text(encoding="utf-8")


def read_cases():
    parts = []
    for split, expected in (("train", 165529), ("val", 33108), ("test", 33110)):
        part = pd.read_csv(PROC_DIR / f"{split}.csv", low_memory=False)
        if len(part) != expected:
            raise ValueError("Incompatible split. Rerun phase3_cleaning_split.py with scikit-learn 1.8.0.")
        parts.append(part.assign(split=split))
    df = pd.concat(parts, ignore_index=True)
    # Recover the original scheme and prefix. Phase 3 stripped both from url_norm.
    raw = pd.read_csv(RAW_CSV, usecols=["URL", "label"])
    raw["url_norm"] = raw.URL.map(normalize_url)
    raw = raw.drop_duplicates("url_norm", keep="first").set_index("url_norm")
    original = raw.loc[df.url_norm]
    if not df.url_norm.is_unique or not np.array_equal(1 - original.label, df.target):
        raise ValueError("Raw rows do not match Phase 3")
    df["homepage"] = original.URL.str.fullmatch(r"https://www\.[^/?#]+/?").to_numpy(dtype=int)
    df["domain_id"] = pd.factorize(df.etld1)[0]
    df["id"] = df.index + 1
    return df


def insert_cases(con, df):
    cases = df.assign(is_web_app=df.etld1.eq("web.app").astype(int),
                      short_html=df.LineOfCode.lt(102).astype(int),
                      similarity100=df.URLSimilarityIndex.eq(100).astype(int),
                      url_length=df.URLLength)
    columns = ["id", "split", "domain_id", "is_web_app", "homepage", "short_html",
               "similarity100", "url_length", "target"]
    cases[columns].to_sql("cases", con, if_exists="append", index=False)
    bad = con.execute("""SELECT domain_id FROM cases GROUP BY domain_id
                          HAVING COUNT(DISTINCT split)>1 LIMIT 1""").fetchone()
    if bad:
        raise ValueError("Domain appears in multiple splits")


def overlap_control(df):
    """Same split sizes, without domain grouping. Diagnostic only, no model fit."""
    rest, test = train_test_split(df, test_size=33110, stratify=df.target, random_state=42)
    train, _ = train_test_split(rest, test_size=33108, stratify=rest.target, random_state=42)
    seen = test.domain_id.isin(train.domain_id)
    return dict(test_rows=len(test), seen_rows=int(seen.sum()),
                seen_domains=int(test.loc[seen, "domain_id"].nunique()))


def run_models(con, df, features):
    train, val, test = (df[df.split == name] for name in ("train", "val", "test"))
    for name, cols in features.items():
        if name == "format_rule":
            threshold = 0.5
            scores = 1 - test.homepage.to_numpy(dtype=float)
        else:
            print(f"Fitting {name}", flush=True)
            clf = HistGradientBoostingClassifier(**CONFIG).fit(train[cols], train.target)
            val_prob = clf.predict_proba(val[cols])[:, 1]
            threshold = tune_threshold(val.target.to_numpy(), val_prob)["best_f1"]["threshold"]
            scores = clf.predict_proba(test[cols])[:, 1]
        con.execute("INSERT INTO variants VALUES (?,?,?)", (name, threshold, json.dumps(cols)))
        con.executemany("INSERT INTO predictions VALUES (?,?,?)",
                        ((name, int(i), float(s)) for i, s in zip(test.id, scores, strict=True)))
        print(name, threshold, flush=True)


def recall_interval(con):
    # Resample whole domain groups to keep related URLs together.
    totals = np.array(con.execute("""
        SELECT SUM(predicted), COUNT(*) FROM test_scores
        WHERE model='url19' AND homepage=1 AND target=1 GROUP BY domain_id
        ORDER BY domain_id
    """).fetchall(), dtype=int)
    rng = np.random.default_rng(42)
    indices = rng.integers(len(totals), size=(10000, len(totals)))
    hits, n = totals[indices].sum(axis=1).T
    return dict(domains=len(totals), repetitions=len(indices),
                interval95=np.quantile(hits/n, [0.025, 0.975]).tolist())


def validate(con, results):
    for row in results:
        if row["n"] != sum(row[k] for k in ("tp", "tn", "fp", "fn")):
            raise ValueError("Invalid confusion matrix")
        if row["cohort"] == "all" and row["n"] != 33110:
            raise ValueError("Incomplete test predictions")
    reference = json.loads((LOG / "phase6_test_evaluation.json").read_text(encoding="utf-8"))
    baseline = reference["track_b_url_only_19"]["HistGradientBoosting"]["test_at_val_best_f1"]
    new = next(r for r in results if r["model"] == "url19" and r["cohort"] == "all")
    if any(new[key] != baseline[key] for key in ("tp", "tn", "fp", "fn")):
        raise ValueError("URL19 did not reproduce the Phase 6 reference. Check versions and input data.")
    if con.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Invalid foreign key")
    if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("Database validation failed")


@threadpool_limits.wrap(limits=4)
def main():
    manifest = json.loads((LOG / "phase4_feature_selection.json").read_text(encoding="utf-8"))
    url = manifest["feature_sets"]["set3_url_only_19"]
    reduced = [c for c in url if c not in {"TLDLegitimateProb", "URLCharProb"}]
    features = {"url19": url, "url17": reduced,
                "url17_sim": reduced + ["URLSimilarityIndex"], "format_rule": ["homepage"]}
    df = read_cases()
    report = dict(sklearn=sklearn.__version__, config=CONFIG, features=features,
                  random_split=overlap_control(df))
    # Stage locally so a failed run leaves the previous database intact.
    stage = DB.with_suffix(".building")
    if stage.exists():
        stage.unlink()
    with closing(sqlite3.connect(stage)) as con:
        con.row_factory = sqlite3.Row
        con.executescript(query("schema"))
        insert_cases(con, df)
        run_models(con, df, features)
        report["retrieval"] = evaluate_recommendations(con, df, reduced)
        report["thresholds"] = dict(con.execute("SELECT name,threshold FROM variants"))
        report["homepage_recall"] = recall_interval(con)
        for name in ("bias", "metrics", "fixed_threshold", "recommendations"):
            report[name] = [dict(row) for row in con.execute(query(name))]
        validate(con, report["metrics"])
        con.commit()
    os.replace(stage, DB)
    from study_figure import plot_results
    plot_results(report, ROOT / "reports" / "figures" / "fig12_bias_study.png")
    (LOG / "phase8_bias_study.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for row in report["metrics"]:
        if row["cohort"] in ("all", "www_home"):
            print(row)
    print(report["retrieval"])


if __name__ == "__main__":
    main()
