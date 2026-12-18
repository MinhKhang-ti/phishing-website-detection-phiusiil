"""Fit PhishLens research candidates without modifying the deployed demo."""
from collections import Counter
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits
import joblib
import numpy as np
import pandas as pd

from demo_model import POPULARITY, ROOT
from external_study import pool, encode
from popularity import ranks
from prepare_infrastructure import OUT, AGE, DNS, RECENT_DB, RECENT

MODEL = ROOT / "models/infrastructure.joblib"
# Seven controls share the same host encoder, text classifier, and training split.
VARIANTS = {
    "combined_2019": ["historic"],
    "combined_2026": ["recent"],
    "add_age": ["recent", "age"],
    "add_dns": ["recent", "dns"],
    "missing_flags": ["recent", "available"],
    "add_both": ["recent", "age", "dns"],
    "both_2019": ["historic", "age", "dns"],
}


def fresh(split):
    return pd.read_csv(OUT / (split+".csv"), keep_default_na=False, na_values={k:[""] for k in [AGE]+DNS})


def training():
    return pd.concat([pool("uci_train"),pool("train"),fresh("train")],ignore_index=True)


def signals(df):
    features = df.reindex(columns=[AGE]+DNS).to_numpy(dtype=float)
    return dict(historic=ranks(df.group), recent=ranks(df.group, RECENT_DB, RECENT),
                age=features[:,0], dns=features[:,1:],
                available=np.isfinite(features[:, :2]).astype(float))


def inputs(x, side, name):
    return np.column_stack([x]+[side[k] for k in VARIANTS[name]])


@threadpool_limits.wrap(limits=4)
def fit():
    df = training()
    print("Training rows",len(df),flush=True)
    vocab = {k:i for i,(k,_) in enumerate(Counter(h.split(".")[-1] for h in df.host).most_common(200),1)}
    text = clone(joblib.load(POPULARITY)["text_model"]).fit(df.host, df.target)
    print("Fitted joint TF-IDF",flush=True)
    x = encode(df,vocab)
    side = signals(df)
    trees = {}
    for key in VARIANTS:
        print("Fitting",key,flush=True)
        trees[key] = HistGradientBoostingClassifier(max_iter=150, min_samples_leaf=30, max_leaf_nodes=63,
                    categorical_features=[20], random_state=42).fit(inputs(x,side,key), df.target)
    joblib.dump(dict(vocabulary=vocab, text_model=text, trees=trees, rows=len(df),
                     percentiles=np.nanpercentile(inputs(x,side,"combined_2019"),[5,50,95],axis=0)),
                MODEL,compress=3)


if __name__=="__main__":
    fit()
