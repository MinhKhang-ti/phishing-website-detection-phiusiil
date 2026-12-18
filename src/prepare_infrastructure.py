"""Pin the public source files and isolate unseen groups. No visits to listed URLs."""
from hashlib import sha256
import json
from urllib.request import urlopen
from zipfile import ZipFile

import pandas as pd

from demo_model import ROOT, PROCESSED, approx_etld1, parse_input, split_host
from prepare_external import split, describe, OUT as OLD
from popularity import build_snapshot, RECENT_DB, RECENT

RAW = ROOT / "data/raw"
OUT = PROCESSED / "infrastructure"
NEW = "phishing_features_2026.zip"
TR = "tranco_N4J7W.csv"
SSL = "uci_327.zip"
SOURCES = {
    NEW: ("https://www.kaggle.com/api/v1/datasets/download/elifzelik/phishing-url-features-dataset",
          "ff62467bdd5e3efd5e54950a52629b4730692370f30f28ed4168811825d98827"),
    TR: ("https://tranco-list.eu/download/N4J7W/1000000", RECENT[2]),
    SSL: ("https://archive.ics.uci.edu/static/public/327/phishing+websites.zip",
          "514f582cb44cba17251baf1d59f64cddff16efa2b644d091ce8d2a1e8d492940")
}
DNS = ["dns_resolves", "has_mx_record", "has_txt_record", "has_ns_record",
       "ttl_value", "ip_count", "cname_count", "resolves_to_private_ip"]
AGE = "domain_age_days"


def fetch():
    RAW.mkdir(exist_ok=True, parents=True)
    for filename, (url, digest) in SOURCES.items():
        path = RAW / filename
        if not path.is_file():
            with urlopen(url, timeout=150) as response:
                data = response.read(100_000_000)
            if sha256(data).hexdigest() != digest:
                raise ValueError("Unexpected download " + filename)
            path.write_bytes(data)
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected source " + filename)


def host_of(url):
    try:
        return split_host(parse_input(url)[1])[0]
    except ValueError:
        return None


def old_groups():
    groups = set()
    for key in ("train","val","test"):
        df = pd.read_csv(PROCESSED / (key+".csv"), usecols=["url_norm","etld1"], keep_default_na=False)
        groups.update(df.etld1)
        groups.update(approx_etld1(split_host(u)[0]) for u in df.url_norm)
    for key in ("train","val","test","webpage"):
        groups.update(pd.read_csv(OLD / (key+".csv"), usecols=["group"], keep_default_na=False).group)
    return groups


def prepare():
    fetch()
    build_snapshot(RAW / TR, RECENT_DB, RECENT)
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ["url", "label", "whois_success", "creation_year", "success", AGE] + DNS
    with ZipFile(RAW / NEW) as archive, archive.open("final_dataset.csv") as file:
        df = pd.read_csv(file, usecols=cols, keep_default_na=False)
    df = df.rename(columns={"label":"target"})
    assert set(df.target)=={0,1}
    audit = dict(sha256={f:d for f,(_,d) in SOURCES.items()}, raw=len(df))
    df["host"] = df.pop("url").map(host_of)
    df = df.dropna(subset=["host"]).copy()
    audit["valid"] = len(df)
    # Drop conflicting hosts, then retain one complete observation per host.
    unique = df[["host","target"]].drop_duplicates()
    conflicts = unique.loc[unique.host.duplicated(keep=False),"host"].unique()
    audit["conflicts"] = len(conflicts)
    df = df[~df.host.isin(conflicts)].drop_duplicates("host").copy()
    audit["unique"] = len(df)
    df["group"] = df.host.map(approx_etld1)
    assigned = old_groups()
    df = df.loc[~df.group.isin(assigned)].copy()
    audit["excluded_old"] = audit["unique"] - len(df)
    # Zero age with no creation date is not evidence of a newly created domain.
    df.loc[(df.whois_success!=1)|(df.creation_year<=0)|(df[AGE]<=0), AGE] = float("nan")
    df.loc[df.success!=1, DNS] = float("nan")
    df = df[["host","group","target", AGE]+DNS]
    train, rest = split(df, .30)
    val, test = split(rest, .50)
    for key, part in (("train",train),("val",val),("test",test)):
        if assigned.intersection(part.group) or part.target.nunique()!=2:
            raise ValueError("Invalid groups in " + key)
        assigned.update(part.group)
        audit[key] = describe(part)
        for field in (AGE, DNS[0]):
            audit[key][field+"_missing"] = [int(part.loc[part.target==k,field].isna().sum()) for k in (0,1)]
        part.to_csv(OUT / (key+".csv"), index=False)
    (OUT / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    prepare()
