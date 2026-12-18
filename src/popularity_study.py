"""Compare popularity and threshold changes independently with the existing blend."""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import precision_recall_curve
from threadpoolctl import threadpool_limits

from demo_model import ROOT, CANDIDATE, POPULARITY, choose_threshold, decision_bounds
from external_study import pool, encode, measure
from popularity import ranks, DATE, SNAPSHOT, DIGEST

LOG = ROOT / "reports/logs/popularity_study.json"
VAL = ("uci_val", "val")
TEST = ("uci_test", "test", "webpage")


def calibrate(sets, target=.90):
    """Equal validation source weight. Protect recall separately in both sources."""
    labels = np.concatenate([y for y, p in sets])
    scores = np.concatenate([p for y, p in sets])
    weights = np.concatenate([np.full(len(y), 1/len(y)) for y, p in sets])
    precision, recall, thresholds = precision_recall_curve(labels, scores, sample_weight=weights)
    f1 = 2*precision*recall / np.maximum(precision+recall, 1e-12)
    binary = float(thresholds[np.argmax(f1[:-1])])
    lows = []
    for y, p in sets:
        _, r, t = precision_recall_curve(y, p)
        lows.append(float(t[r[:-1] >= target].max()))
    low = min(lows)
    possible = thresholds[(precision[:-1] >= target) & (thresholds > low)]
    if not possible.size:
        raise ValueError("No feasible high threshold")
    return binary, dict(low=low, high=float(possible.min()), target=target)


def evaluate(df, x, p, result):
    y = df.target.to_numpy()
    m = measure(df, x, p, result["threshold"], result["bounds"])
    ranked = np.isfinite(x[:, -1])
    low = p < result["bounds"]["low"]
    m["ranked"] = [int((ranked & (y==i)).sum()) for i in (0,1)]
    m["ranked_phish_low"] = int((ranked & low & (y==1)).sum())
    m["phish_low_rate"] = m["low"][1] / int(y.sum())
    m["review_rate"] = sum(m["review"]) / len(y)
    m["high_precision"] = m["high"][1] / max(sum(m["high"]), 1)
    return m


@threadpool_limits.wrap(limits=4)
def main():
    base = joblib.load(CANDIDATE)
    if base["report"]["selected_on_validation"] != "blend":
        raise ValueError("Rebuild the reference blend first")
    vocab = base["vocabulary"]
    train = pd.concat([pool("uci_train"), pool("train")], ignore_index=True)
    assigned = set(train.group)
    def matrix(df):
        return np.column_stack((encode(df, vocab), ranks(df.group)))
    x = matrix(train)
    tree = HistGradientBoostingClassifier(max_iter=150, min_samples_leaf=30, max_leaf_nodes=63,
                                           categorical_features=[20], random_state=42).fit(x, train.target)
    print("Fitted", len(x), "rows", flush=True)
    def load(name):
        df = pool(name)
        if name=="uci_val":
            df = df.loc[~df.group.isin(assigned)]
        if assigned.intersection(df.group):
            raise ValueError("Group overlap in " + name)
        assigned.update(df.group)
        a = matrix(df)
        text = base["text_model"].predict_proba(df.host)[:, 1]
        return df, a, {"blend": (base["model"].predict_proba(a[:, :21])[:, 1]+text)/2,
                       "rank": (tree.predict_proba(a)[:, 1]+text)/2}

    valid = {name: load(name) for name in VAL}
    experiments = {}
    for variant in ("blend", "rank"):
        sets = [(df.target.to_numpy(), scores[variant]) for df, a, scores in valid.values()]
        y, p = sets[0]
        for adjusted in (False, True):
            threshold, bounds = (calibrate(sets) if adjusted else
                                 (choose_threshold(y, p), decision_bounds(y, p)))
            key = variant + ("_adjusted" if adjusted else "")
            r = dict(rows=len(x), width=21+int(variant=="rank"), threshold=threshold, bounds=bounds)
            for name, (df, a, scores) in valid.items():
                r[name] = evaluate(df, a, scores[variant], r)
            r["mean_ap"] = float(np.mean([r[k]["ap"] for k in VAL]))
            experiments[key] = r
    # Compare AP before any test inference. Require improvement on both sources.
    selected = "rank_adjusted" if all(experiments["rank"][k]["ap"] > experiments["blend"][k]["ap"]
                                      for k in VAL) else "blend_adjusted"
    print("Selected", selected, flush=True)
    for name in TEST:
        df, a, scores = load(name)
        for key, r in experiments.items():
            r[name] = evaluate(df, a, scores[key.split("_")[0]], r)
    report = dict(snapshot=SNAPSHOT, date=DATE, sha256=DIGEST, ngram_count=base["report"]["ngram_count"],
                  train_ranked=int(np.isfinite(x[:,-1]).sum()), selected_on_validation=selected,
                  experiments=experiments)
    LOG.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    if selected=="rank_adjusted":
        base.update(model=tree, percentiles=np.nanpercentile(x, [5,50,95], axis=0))
    base["report"] = report
    joblib.dump(base, POPULARITY, compress=3)
    for key, r in experiments.items():
        print(key, r["threshold"], r["bounds"])
        for name in VAL+TEST:
            m = r[name]
            print(name, *[round(m[k]*100,2) for k in ("ap","f1","phish_low_rate","review_rate","high_precision")],
                  "low", m["low"], "high", m["high"], "ranked", m["ranked"], m["ranked_phish_low"])


if __name__ == "__main__":
    main()
