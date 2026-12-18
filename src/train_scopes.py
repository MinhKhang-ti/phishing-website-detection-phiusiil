"""Compare the old URL-label projection against separate homepage/path estimators."""
from collections import Counter
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_curve
from threadpoolctl import threadpool_limits

from demo_model import ARTIFACT, ROOT, host_scores
from popularity import ranks, RECENT_DB, RECENT, SNAPSHOT
from scope_features import SCOPED, PATH_LABELS, domain_matrix
from prepare_scopes import OUT
from subdomains import inputs, parts, score_home, split_matrix, DIGEST
from sklearn.base import clone

LOG = ROOT / "reports/logs/scope_study.json"
SOURCES = ("uci","old","new","mendeley")


def load_scope(scope):
    return pd.concat([pd.read_csv(OUT/f"{s}_{scope}.csv",keep_default_na=False) for s in SOURCES],
                     ignore_index=True)


def cutoffs(df, scores):
    # Each source receives equal validation weight, independent of its sample count.
    w = 1/df.groupby("source").source.transform("size").to_numpy()
    p,r,t = precision_recall_curve(df.target, scores, sample_weight=w)
    f1 = 2*p*r/np.maximum(p+r,1e-12)
    threshold = float(t[f1[:-1].argmax()])
    for target in (.90,.95,.98,.99):
        lower,upper = t[r[:-1]>=target],t[p[:-1]>=target]
        if len(lower) and len(upper) and lower.max()<upper.min():
            return threshold,dict(low=float(lower.max()),high=float(upper.min()),target=target)
    raise ValueError("Cannot set a review interval")


def metrics(y, score, threshold, bounds):
    tn,fp,fn,tp = map(int,confusion_matrix(y,score>=threshold,labels=[0,1]).ravel())
    def count(mask):
        return [int((mask & (y==v)).sum()) for v in (0,1)]
    low = score<bounds["low"]
    high = score>=bounds["high"]
    return dict(n=len(y), tn=tn,fp=fp,fn=fn,tp=tp, f1=2*tp/max(2*tp+fp+fn,1),
                low=count(low), high=count(high), review=count(~(low|high)))


def match_errors(y, previous, current, bounds):
    """Maximize coverage with no more of either decisive error on validation."""
    pos,neg = y==1,y==0
    nlow = int((previous[pos]<bounds["low"]).sum())
    nhigh = int((previous[neg]>=bounds["high"]).sum())
    lo = float(np.sort(current[pos])[nlow])
    hi = float(np.nextafter(np.sort(current[neg])[::-1][nhigh],np.inf))
    if lo>=hi:
        raise ValueError("Overlapping bounds")
    return dict(low=lo, high=hi, max_phish_low=nlow, max_legit_high=nhigh)


def fit_subdomain(hosts, matrix, target):
    parsed = [parts(host) for host in hosts]
    idx = [i for i, (prefix, _, _) in enumerate(parsed) if prefix]
    rows = [parsed[i] for i in idx]
    counts = Counter(p for p, _, _ in rows)
    sizes = Counter(g for _, g, _ in rows)
    weights = np.array([sizes[g] for _, g, _ in rows]) ** (-.5)
    weights /= weights.mean()
    x, strings = inputs(matrix[idx], rows, counts, training=True)
    y = target[idx]
    tfidf = TfidfVectorizer(analyzer="char", ngram_range=(2,4), min_df=3, sublinear_tf=True)
    linear = LogisticRegression(C=10, solver="liblinear", max_iter=300, random_state=42)
    linear.fit(tfidf.fit_transform(strings), y, sample_weight=weights)
    split = dict(prefix=clone(tfidf), parent=clone(tfidf), linear=clone(linear))
    split["linear"].fit(split_matrix(split, rows, fit=True), y, sample_weight=weights)
    # Balance total class mass in the structural model only.
    for label in (0,1):
        weights[y==label] *= len(y)/2/weights[y==label].sum()
    tree = HistGradientBoostingClassifier(max_iter=130, min_samples_leaf=40,
            l2_regularization=2, max_leaf_nodes=23, categorical_features=[20],
            random_state=42, early_stopping=False)
    tree.fit(x, y, sample_weight=weights)
    return dict(tree=tree, linear=linear, tfidf=tfidf, counts=counts, split=split)


def parent_weights(train):
    """Estimate prefix support only from distinct non-private training hosts."""
    counts = Counter()
    for host, target in zip(train.host, train.target, strict=True):
        prefix, _, private = parts(host)
        if prefix.isalpha() and not private:
            counts[prefix, target] += 1
    # One observation per prefix and parent. Laplace smoothing, capped at 90%.
    return {p: min(.9, (n+1)/(n+counts[p,1]+2)) for (p,y),n in counts.items()
            if y==0 and n>=3 and n>counts[p,1]}


def upgrade_home(models, home, df, x, vocab):
    """Retain v1 cutoffs and compare the policies on identical validation/test rows."""
    parsed = [parts(h) for h in df.host]
    parent = pd.Series([g for _,g,_ in parsed], index=df.index)
    if df.groupby(parent).split.nunique().max()!=1:
        raise ValueError("Public suffix parent overlaps between partitions")
    sub = np.array([bool(p) for p,_,_ in parsed])
    tr = df.split.eq("train").to_numpy()
    models["subdomain"] = fit_subdomain(df.host[tr], x[tr], df.target.to_numpy()[tr])
    models["subdomain"]["parent_weights"] = parent_weights(df[tr])
    report = dict(train=int((tr & sub).sum()), parents=int(parent[tr & sub].nunique()),
                  psl_sha256=DIGEST, features=models["subdomain"]["tree"].n_features_in_)
    home["v1"] = home["test"]
    home["subdomains"] = report
    for split in ("val", "test"):
        mask = df.split.eq(split).to_numpy()
        frame = df[mask]
        y = frame.target.to_numpy()
        before = models["home"].predict_proba(x[mask])[:,1]
        bundle = dict(models, vocabulary=vocab, report={"home":home})
        weights = (1/3,.30,.275,.25,.225,.20,.15,.10,0.) if split=="val" else (1/3,.30)
        after, features, details = score_home(bundle, frame.host, x[mask], trial_weights=weights)
        v2 = after.copy()
        for i, row in details.items():
            if "base" in row:
                v2[i] = row["base"]
        domain = sub[mask]
        ranked = np.isfinite(features[:,23:25]).any(axis=1)
        if not np.array_equal(after[~domain], before[~domain]):
            raise AssertionError("Root score changed")
        def measure(scores, select):
            return metrics(y[select], scores[select], home["threshold"], home["bounds"])
        report[split] = {}
        stable = np.array([i for i,r in details.items() if "split" in r], dtype=int)
        trial = {"v2.1":measure(after, stable)}
        for weight in weights:
            candidate = after.copy()
            candidate[stable] = [details[i]["split"]["scores"][str(weight)] for i in stable]
            trial[str(weight)] = measure(candidate, stable)
        report[split]["split_tfidf"] = trial
        print(split, "TF-IDF", trial["v2.1"], trial["0.3"], flush=True)
        for name, select in (("all",domain), ("ranked",domain & ranked), ("unranked",domain & ~ranked)):
            report[split][name] = dict(before=measure(before,select), v2=measure(v2,select),
                                       after=measure(after,select), adjusted=int(((v2!=after)&select).sum()))
        print(split, report[split]["all"], flush=True)
        if split=="test":
            home["v2"] = measure(v2, np.ones(len(frame),dtype=bool))
            home["test"] = {k:measure(after,frame.source.eq(k).to_numpy()) for k in SOURCES}
            home["test"]["all"] = measure(after, np.ones(len(frame),dtype=bool))
            print("Home v2.1",home["test"]["all"],flush=True)


@threadpool_limits.wrap(limits=4)
def train():
    data = {s:load_scope(s) for s in ("home","path")}
    both = pd.concat([df[["group","split"]] for df in data.values()])
    if both.groupby("group").split.nunique().max()!=1:
        raise ValueError("Group leakage between tasks")
    old = joblib.load(ARTIFACT)
    study = {}
    models = {}
    for kind,df in data.items():
        is_home = kind=="home"
        usable = np.ones(len(df),dtype=bool) if is_home else df.source.ne("uci").to_numpy()
        tr = df.split.eq("train").to_numpy() & usable
        val = df.split.eq("val").to_numpy() & usable
        test = df.split.eq("test").to_numpy()
        if is_home:
            vocab = {k:i for i,(k,_) in enumerate(Counter(h.split(".")[-1] for h in df.host[tr]).most_common(200),1)}
            hist, recent = ranks(df.group),ranks(df.group,RECENT_DB,RECENT)
            x = domain_matrix(df.host,vocab,hist,recent)
        else:
            x = df[list(PATH_LABELS)].to_numpy(dtype=float)
        tree = HistGradientBoostingClassifier(max_iter=150,min_samples_leaf=55,l2_regularization=1,
               max_leaf_nodes=31,categorical_features=[20] if is_home else None,random_state=42)
        tree.fit(x[tr],df.target[tr])
        valid_scores = tree.predict_proba(x[val])[:,1]
        threshold,bounds = cutoffs(df[val],valid_scores)
        if is_home:
            ref_scores = host_scores(old,x[val],df.host[val],hist[val])
            bounds = match_errors(df.target.to_numpy()[val],ref_scores,valid_scores,old["report"]["bounds"])
        print(kind,threshold,bounds,flush=True)
        m = dict(train=int(tr.sum()),validation=int(val.sum()),threshold=threshold,bounds=bounds,
                 test={},features=x.shape[1])
        if is_home:
            m["previous"] = {}
            ref = old["report"]
            baseline = host_scores(old,x[test],df.host[test],hist[test])
            models["percentiles"] = np.nanpercentile(x[tr],[5,50,95],axis=0)
        scores = tree.predict_proba(x[test])[:,1]
        sub = df[test].reset_index(drop=True)
        for source in (*SOURCES,"all"):
            idx = sub.source.eq(source).to_numpy() if source!="all" else usable[test]
            y = sub.target.to_numpy()[idx]
            m["test"][source] = metrics(y,scores[idx],threshold,bounds)
            if is_home:
                m["previous"][source] = metrics(y,baseline[idx],ref["models"]["host"]["threshold"],ref["bounds"])
            print(source,m["test"][source])
        study[kind] = m
        models[kind] = tree
        if is_home:
            upgrade_home(models,m,df,x,vocab)
    joblib.dump(dict(**models,report=study,vocabulary=vocab,snapshots=(SNAPSHOT,RECENT)),SCOPED,compress=3)
    LOG.write_text(json.dumps(study,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    train()
