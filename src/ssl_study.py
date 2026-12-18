"""Separate diagnostic on UCI 327. No host identifiers exist to join with PhishLens."""
from io import BytesIO
from zipfile import ZipFile
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedGroupKFold
from threadpoolctl import threadpool_limits

from prepare_infrastructure import RAW, SSL


@threadpool_limits.wrap(limits=4)
def ssl_control():
    with ZipFile(RAW / SSL) as archive:
        content = archive.read("Training Dataset.arff").decode("ascii")
    header, rows = content.split("@data")
    fields = [l.split()[1].lower() for l in header.splitlines() if l.lower().startswith("@attribute")]
    data = np.loadtxt(BytesIO(rows.encode()),delimiter=",", dtype=np.int8)
    assert fields[-1]=="result" and data.shape==(11055,len(fields))
    x, y = data[:,:-1], (data[:,-1]==-1).astype(int)
    _, groups = np.unique(x,axis=0,return_inverse=True)
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=42).split(x,y,groups))
    base = fields[:7]
    infra = ["age_of_domain","dnsrecord","web_traffic"]
    variants = {"url":base,"url_infra":base+infra,"url_ssl":base+["sslfinal_state"],
                "url_infra_ssl":base+infra+["sslfinal_state"]}
    results = {}
    for key, names in variants.items():
        a = x[:, [fields.index(n) for n in names]]
        pred = np.empty_like(y)
        for train,test in folds:
            if set(groups[train]).intersection(groups[test]):
                raise ValueError("Repeated vector across folds")
            clf = HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=15,random_state=42)
            pred[test] = clf.fit(a[train],y[train]).predict(a[test])
        results[key] = dict(features=names,f1=float(f1_score(y,pred)),precision=float(precision_score(y,pred)),
                            recall=float(recall_score(y,pred)))
    return dict(dataset="UCI 327", rows=len(y), phishing=int(y.sum()), groups=len(np.unique(groups)),
                folds=5, experiments=results)


if __name__=="__main__":
    print(ssl_control())
