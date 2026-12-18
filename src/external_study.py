"""Compare the deployed baseline, data-only augmentation and structural features."""
from collections import Counter
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import average_precision_score, confusion_matrix
from threadpoolctl import threadpool_limits

from demo_model import (PROCESSED, ROOT, host_features, split_host, extended_features, approx_etld1,
                        choose_threshold, decision_bounds)
from prepare_external import OUT

LOG = ROOT / "reports/logs/external_study.json"
CANDIDATE = ROOT / "models/external.joblib"


def pool(name):
    if name.startswith("uci_"):
        df = pd.read_csv(PROCESSED / (name[4:] + ".csv"), usecols=["url_norm", "etld1", "target"],
                         keep_default_na=False)
        df["host"] = df.url_norm.map(lambda v: split_host(v)[0])
        df["group"] = df.host.map(approx_etld1)
    else:
        df = pd.read_csv(OUT / (name+".csv"), keep_default_na=False)
    return df[["host", "group", "target"]]


def encode(df, vocabulary):
    return np.asarray([host_features(h) + extended_features(h, vocabulary) for h in df.host], dtype=float)


def measure(data, x, score, threshold, bounds):
    y = data.target.to_numpy()
    tn, fp, fn, tp = map(int, confusion_matrix(y, score >= threshold).ravel())
    low, high = score < bounds["low"], score >= bounds["high"]
    # Same proxy as the prior audit: 3+ labels, excluding IP literals.
    multi = (x[:, 1] >= 3) & (x[:, 7] == 0) & (y == 0)
    return dict(n=len(y), fp=fp, fn=fn, tp=tp, tn=tn, f1=2*tp/(2*tp+fn+fp),
                recall=tp/(tp+fn), precision=tp/(tp+fp), fpr=fp/(tn+fp),
                ap=float(average_precision_score(y, score)), multi_legit=int(multi.sum()),
                multi_fp=int((multi & (score>=threshold)).sum()),
                multi_high=int((multi & high).sum()), multi_review=int((multi & ~high & ~low).sum()),
                low=[int((low & (y==k)).sum()) for k in (0,1)],
                review=[int((~low & ~high & (y==k)).sum()) for k in (0,1)],
                high=[int((high & (y==k)).sum()) for k in (0,1)])


@threadpool_limits.wrap(limits=4)
def main():
    audit = json.loads((OUT / "audit.json").read_text(encoding="utf-8"))
    original = pool("uci_train")
    train = pd.concat([original, pool("train")], ignore_index=True)
    validation = {k: pool(k) for k in ("uci_val", "val")}
    # A Phase 3 group taken from the raw Domain field can differ from the parsed host.
    val_uci = validation["uci_val"]
    duplicate = val_uci.group.isin(original.group)
    audit["uci_val_overlap_removed"] = int(duplicate.sum())
    validation["uci_val"] = val_uci.loc[~duplicate]
    vocabulary = {t: i for i, (t, _) in enumerate(
        Counter(h.split(".")[-1] for h in train.host).most_common(200), 1)}
    x = encode(train, vocabulary)
    val = {k: encode(v, vocabulary) for k,v in validation.items()}
    y = train.target.to_numpy()
    report = {"sources": audit, "experiments": {}}
    models = {}
    text_model = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(2, 4), min_df=20, max_features=50000,
                        sublinear_tf=True, dtype=np.float32),
        LogisticRegression(solver="liblinear", C=3, max_iter=150, random_state=42)
    ).fit(train.host, y)
    report["ngram_count"] = len(text_model[0].vocabulary_)

    def predict(name, df, matrix):
        model = models[name]
        p = model.predict_proba(matrix[:, :model.n_features_in_])[:, 1]
        if name == "blend":
            p = (p + text_model.predict_proba(df.host)[:, 1]) / 2
        return p

    # Same UCI validation thresholds procedure for every experiment.
    for name, size, width in [("original", len(original), 14), ("more_data", len(train), 14),
                              ("structure", len(train), x.shape[1]), ("blend", len(train), x.shape[1])]:
        print(name, size, width, flush=True)
        if name == "blend":
            models[name] = models["structure"]
        else:
            models[name] = HistGradientBoostingClassifier(
                max_iter=150, min_samples_leaf=30, max_leaf_nodes=63,
                categorical_features=[width-1] if width>14 else None, random_state=42
            ).fit(x[:size,:width], y[:size])
        scores = {k: predict(name, df, val[k]) for k, df in validation.items()}
        pred = scores["uci_val"]
        threshold = choose_threshold(validation["uci_val"].target, pred)
        bounds = decision_bounds(validation["uci_val"].target, pred)
        result = dict(rows=size, width=width, threshold=threshold, bounds=bounds)
        for k, df in validation.items():
            result[k] = measure(df, val[k], scores[k], threshold, bounds)
        result["mean_ap"] = float(np.mean([result[k]["ap"] for k in validation]))
        report["experiments"][name] = result
    selected = max(report["experiments"], key=lambda key: report["experiments"][key]["mean_ap"])
    report["selected_on_validation"] = selected
    assigned = set(train.group)
    for v in validation.values():
        if assigned.intersection(v.group):
            raise ValueError("Overlapping validation data")
        assigned.update(v.group)
    for name in ("uci_test","test","webpage"):
        df = pool(name)
        if assigned.intersection(df.group):
            raise ValueError("Overlapping holdout")
        assigned.update(df.group)
        matrix = encode(df, vocabulary)
        for key in models:
            result = report["experiments"][key]
            result[name] = measure(df, matrix, predict(key, df, matrix), result["threshold"], result["bounds"])
    LOG.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    winner = report["experiments"][selected]
    CANDIDATE.parent.mkdir(exist_ok=True)
    joblib.dump(dict(model=models[selected], text_model=text_model if selected=="blend" else None,
                     vocabulary=vocabulary if winner["width"]>14 else {},
                     report=report, percentiles=np.percentile(x[:winner["rows"],:winner["width"]], [5,50,95], axis=0)),
                CANDIDATE, compress=3)
    print("Selected on validation:", selected)
    for key, r in report["experiments"].items():
        for k in ("uci_val","val","uci_test","test","webpage"):
            m = r[k]
            print(key,k,"AP/F1/Recall/FPR",*[round(m[p],4) for p in ("ap","f1","recall","fpr")],
                  "multi-high", m["multi_high"], "/",m["multi_legit"],"low",m["low"],"high",m["high"])


if __name__ == "__main__":
    main()
