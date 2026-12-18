"""Compare mixed training and infrastructure features on fixed domain splits."""
import json
import joblib
import numpy as np
from sklearn.metrics import f1_score, average_precision_score
from sklearn.base import clone
from threadpoolctl import threadpool_limits

from demo_model import ROOT, POPULARITY, PREVIEW, choose_threshold
from popularity import RECENT
from external_study import pool, encode, measure
from infrastructure_models import MODEL, VARIANTS, fresh, training, signals, inputs, OUT
from popularity_study import calibrate
from ssl_study import ssl_control

LOG = ROOT / "reports/logs/infrastructure_study.json"
VALID = ("uci_val","val","new_val")
TEST = ("uci_test","test","webpage","new_test")


def score_frames():
    old = joblib.load(POPULARITY)
    new = joblib.load(MODEL)
    train = training()
    if len(train)!=new["rows"]:
        raise ValueError("Rebuild combined models first")
    seen = set(train.group)
    for name in VALID + TEST:
        df = fresh(name[4:]) if name.startswith("new_") else pool(name)
        if name=="uci_val":
            df = df.loc[~df.group.isin(seen)]
            if len(df)!=33107:
                raise ValueError("Unexpected overlap in validation")
        if seen.intersection(df.group):
            raise ValueError("Domain overlap in " + name)
        seen.update(df.group)
        side = signals(df)
        x = encode(df, new["vocabulary"])
        before = np.column_stack((encode(df, old["vocabulary"]), side["historic"]))
        p0 = (old["model"].predict_proba(before)[:,1]+old["text_model"].predict_proba(df.host)[:,1])/2
        scores = {"deployed":p0, "recalibrated":p0}
        text = new["text_model"].predict_proba(df.host)[:,1]
        for key,tree in new["trees"].items():
            scores[key] = (tree.predict_proba(inputs(x,side,key))[:,1]+text)/2
        yield name, df, x, scores, np.isfinite(side["age"]) & (side["dns"][:,0]==1)


def summary(df, x, score, observed, result):
    thr = result["threshold"]
    m = measure(df,x,score,thr,result["bounds"])
    y = df.target.to_numpy()
    m["low_phish_rate"] = m["low"][1]/int(y.sum())
    m["review_rate"] = sum(m["review"])/len(y)
    w = 1/df.groupby("group").host.transform("size").to_numpy()
    m["group_weighted_f1"] = float(f1_score(y,score>=thr,sample_weight=w))
    if observed.any():
        # Common subset across variants, keeping the original validation cutoffs.
        m["age_and_resolves"] = dict(n=int(observed.sum()),phishing=int(y[observed].sum()),
           f1=float(f1_score(y[observed],score[observed]>=thr)),
           ap=float(average_precision_score(y[observed],score[observed])))
    return m


def matched_control():
    """Within-source controls, with fixed coverage on every split, no age/DNS missingness."""
    model = joblib.load(MODEL)
    rows = []
    sizes = {}
    for split in ("train", "val", "test"):
        df = fresh(split)
        side = signals(df)
        keep = np.isfinite(side["age"]) & np.isfinite(side["dns"]).all(axis=1) & (side["dns"][:,0]==1)
        df = df.loc[keep]
        sizes[split] = len(df)
        rows.append((encode(df,model["vocabulary"]), {k:v[keep] for k,v in side.items()},
                     model["text_model"].predict_proba(df.host)[:,1], df.target.to_numpy()))
    out = {}
    for key in ("combined_2019","combined_2026","add_age","add_dns","add_both","both_2019"):
        tree = clone(model["trees"][key])
        tree.fit(inputs(rows[0][0],rows[0][1],key),rows[0][3])
        val,test = [(tree.predict_proba(inputs(x,s,key))[:,1]+p)/2 for x,s,p,y in rows[1:]]
        threshold = choose_threshold(rows[1][3],val)
        out[key] = dict(threshold=threshold, f1=float(f1_score(rows[2][3],test>=threshold)),
                        ap=float(average_precision_score(rows[2][3],test)))
    return dict(sizes=sizes,experiments=out)


def export_preview(report):
    """Only export the model whose inputs can all be computed offline for a new URL."""
    fitted = joblib.load(MODEL)
    summary = dict(rows=report["train_rows"], test_rows=report["sources"]["test"]["rows"],
                   f1={k:[v[s]["f1"] for s in TEST] for k,v in report["experiments"].items()},
                   ssl={k:v["f1"] for k,v in report["ssl_control"]["experiments"].items()},
                   matched={k:v["f1"] for k,v in report["matched"]["experiments"].items()},
                   matched_rows=report["matched"]["sizes"]["test"])
    joblib.dump(dict(models={"host":fitted["trees"]["combined_2026"]}, vocabulary=fitted["vocabulary"],
                     text_model=fitted["text_model"], bounds=report["experiments"]["combined_2026"]["bounds"],
                     snapshot=RECENT, summary=summary), PREVIEW, compress=3)


@threadpool_limits.wrap(limits=4)
def main():
    frames = score_frames()
    validation = [next(frames) for _ in VALID]
    reference = joblib.load(POPULARITY)["report"]
    before = reference["experiments"][reference["selected_on_validation"]]
    experiments = {}
    for key in ("deployed","recalibrated",*VARIANTS):
        pairs = [(d.target.to_numpy(),s[key]) for _,d,_,s,_ in validation]
        if key=="deployed":
            threshold,bounds = before["threshold"],before["bounds"]
        else:
            threshold,bounds = calibrate(pairs)
        r = dict(threshold=threshold,bounds=bounds)
        for name,df,x,s,observed in validation:
            r[name] = summary(df,x,s[key],observed,r)
        r["mean_validation_ap"] = float(np.mean([r[k]["ap"] for k in VALID]))
        experiments[key] = r
    # Allow only time-conservative, offline features for replacement.
    compatible = all(experiments["combined_2019"][v]["ap"]>=experiments["deployed"][v]["ap"] for v in VALID)
    for name,df,x,s,observed in frames:
        for key,r in experiments.items():
            r[name] = summary(df,x,s[key],observed,r)
        if name!="new_test":
            for k in ("low","review","high","fp","fn"):
                if experiments["deployed"][name][k]!=before[name][k]:
                    raise ValueError("Failed baseline check for " + name)
    report = dict(sources=json.loads((OUT/"audit.json").read_text(encoding="utf-8")),
                  train_rows=joblib.load(MODEL)["rows"], eligible_on_validation=compatible,
                  experiments=experiments, ssl_control=ssl_control(), matched=matched_control())
    LOG.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    export_preview(report)
    print("Offline candidate eligible:",compatible)
    for key,r in experiments.items():
        print(key,"AP val",*[round(r[v]["ap"]*100,2) for v in VALID],"F1 test",
              *[round(r[v]["f1"]*100,2) for v in TEST],"new subset",round(r["new_test"]["age_and_resolves"]["f1"]*100,2))


if __name__=="__main__":
    main()
