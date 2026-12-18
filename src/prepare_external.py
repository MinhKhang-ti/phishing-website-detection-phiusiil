"""Create disjoint domain pools for the PhishLens extension."""
import json
from hashlib import sha256

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from demo_model import PROCESSED, parse_input, normalize_url, approx_etld1, split_host
from download_external import RAW, SOURCES, KAGGLE_HASH

OUT = PROCESSED / "external"


def clean_source(name, excluded):
    url, label, mapping = {
        "legitphish": ("URL", "ClassLabel", {1: 0, 0: 1}),
        "webpage": ("url", "status", {"legitimate": 0, "phishing": 1}),
        "malicious_phish": ("url", "type", {"benign": 0, "phishing": 1}),
    }[name]
    path = RAW / f"{name}.csv"
    digest = sha256(path.read_bytes()).hexdigest()
    if digest != (KAGGLE_HASH if name == "malicious_phish" else SOURCES[name][2]):
        raise ValueError("Re-download " + name)
    raw = pd.read_csv(path, usecols=[url, label], low_memory=False)
    records = []
    for value, y in zip(raw[url], raw[label]):
        if y not in mapping:
            continue
        try:
            host = normalize_url(parse_input(value)[0])
        except ValueError:
            continue
        records.append((host, mapping[y]))
    df = pd.DataFrame(records, columns=["host", "target"])
    unique = df.drop_duplicates()
    conflict = unique.host.duplicated(keep=False)
    hosts = unique.loc[~conflict].copy()
    hosts["group"] = hosts.host.map(approx_etld1)
    fresh = hosts[~hosts.group.isin(excluded)].reset_index(drop=True)
    stats = dict(sha256=digest, raw=len(raw), labels_selected=int(raw[label].isin(mapping).sum()),
                 accepted=len(df), conflicting_hosts=int(conflict.sum()//2), unique_hosts=len(hosts),
                 removed_overlap=len(hosts)-len(fresh), **describe(fresh))
    return fresh, stats


def describe(df):
    multi = df.host.str.count("[.]").ge(2) & ~df.host.str.match(r"^\d+(?:\.\d+){3}$|.*:.*")
    return dict(rows=len(df), legitimate=int(df.target.eq(0).sum()), phishing=int(df.target.sum()),
                groups=df.group.nunique(), multi_legit=int((df.target.eq(0) & multi).sum()))


def split(df, ratio):
    left, right = next(GroupShuffleSplit(n_splits=1, test_size=ratio, random_state=42)
                       .split(df, groups=df.group))
    return df.iloc[left], df.iloc[right]


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    original = set()
    for split_name in ("train", "val", "test"):
        df = pd.read_csv(PROCESSED / f"{split_name}.csv", usecols=["etld1", "url_norm"],
                         keep_default_na=False)
        original.update(df.etld1)
        original.update(approx_etld1(split_host(url)[0]) for url in df.url_norm)
    audit = {}
    # Independently audit LegitPhish. Never use it for fitting or scoring.
    _, audit["legitphish"] = clean_source("legitphish", original)
    external, audit["webpage"] = clean_source("webpage", original)
    pool, audit["malicious_phish"] = clean_source("malicious_phish", original | set(external.group))
    training, holdout = split(pool, .30)
    valid, test = split(holdout, .50)
    assigned = original.copy()
    for name, df in (("train", training), ("val", valid), ("test", test), ("webpage", external)):
        if assigned.intersection(df.group) or df.target.nunique() != 2:
            raise ValueError(f"Invalid split {name}")
        assigned.update(df.group)
        df.to_csv(OUT / f"{name}.csv", index=False)
        audit[name+"_split"] = describe(df)
    (OUT / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    prepare()
