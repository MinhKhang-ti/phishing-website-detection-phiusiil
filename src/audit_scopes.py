"""Reproduce the earlier popular-host cohort and audit actual homepage observations separately."""
import json

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from demo_model import ROOT, PREVIEW, ARTIFACT, host_scores, decide
from external_study import pool
from infrastructure_models import fresh
from scope_features import SCOPED, domain_matrix
from subdomains import score_home
from popularity import ranks, RECENT_DB, RECENT
from train_scopes import load_scope

LABEL = {"low":"Nguy cơ thấp","high":"Nguy cơ cao","review":"Cần kiểm tra thêm"}


@threadpool_limits.wrap(limits=3)
def audit():
    model = joblib.load(SCOPED)
    base = joblib.load(ARTIFACT)
    preview = joblib.load(PREVIEW)
    homes = load_scope("home")
    sources = [pool(s) for s in ("uci_test","test","webpage")]+[fresh("test")]
    all_tests = pd.concat([s[["host","group","target"]] for s in sources],ignore_index=True).drop_duplicates()
    results = {}
    for name,df in (("prior_cohort",all_tests),("observed_homepages",homes.loc[homes.split.eq("test")])):
        df = df.loc[df.host==df.group].copy()
        df["rank"] = ranks(df.group,RECENT_DB,RECENT)
        df = df.loc[df["rank"]<=10000].sort_values("rank")
        if name=="prior_cohort":
            df = df.loc[df.target.eq(0)]
            assert len(df)==982 and df.host.is_unique
        assert not set(df.group).intersection(homes.loc[homes.split!="test","group"])
        h = df.host.tolist()
        past,now = ranks(h),df["rank"].to_numpy()
        x = domain_matrix(h,model["vocabulary"],past,now)
        scores = [(host_scores(base,x,h,past),base["report"]["bounds"]),
                  (host_scores(preview,x,h,now),preview["bounds"]),
                  (score_home(model,h,x)[0],model["report"]["home"]["bounds"])]
        out = pd.DataFrame({"Tên miền gốc":h,"Hạng Tranco N4J7W":now.astype(int)})
        results[name] = {}
        for label,(p,bounds) in zip(["Bản cũ","Thử nghiệm 2026","Trang chủ tách riêng"],scores):
            kinds = np.array([decide(v,bounds) for v in p])
            results[name][label] = {k:[int(((kinds==k)&(df.target.to_numpy()==v)).sum()) for v in (0,1)]
                                    for k in LABEL}
            out[label] = [LABEL[k] for k in kinds]
            out["Điểm "+label.lower()+" /100"] = np.round(p*100,2)
        if name=="prior_cohort":
            out.iloc[:,:6].to_csv(ROOT/"reports/popular_domains_982.csv",index=False,encoding="utf-8-sig")
            out.to_csv(ROOT/"reports/popular_domains_scoped.csv",index=False,encoding="utf-8-sig")
    text = json.dumps(results,ensure_ascii=False,indent=2)
    (ROOT/"reports/logs/scope_audit.json").write_text(text+"\n",encoding="utf-8")
    print(text)


if __name__=="__main__":
    audit()
