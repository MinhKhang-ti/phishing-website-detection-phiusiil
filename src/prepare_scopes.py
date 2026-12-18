"""Recover original URL shapes without moving groups across existing partitions."""
import pandas as pd
from zipfile import ZipFile

from demo_model import PROCESSED, parse_input, split_host, approx_etld1
from external_study import pool
from infrastructure_models import fresh
from prepare_infrastructure import RAW, NEW
from scope_features import path_counts, PATH_LABELS

OUT = PROCESSED / "scopes"


def partition(source):
    if source=="mendeley":
        return dict.fromkeys(pool("webpage").host,"test")
    get = fresh if source=="new" else pool
    return {h:k for k in ("train","val","test") for h in get(k).host}


def entries(source):
    if source=="uci":
        for k in ("train","val","test"):
            df = pd.read_csv(PROCESSED/(k+".csv"),usecols=["url_norm","target"],keep_default_na=False)
            for url,label in zip(df.url_norm,df.target):
                try:
                    _,norm,_,port = parse_input("https://"+url)
                except ValueError:
                    continue
                host,_,rest = split_host(norm)
                if port is None:
                    yield k,host,rest,label
        return
    groups = partition(source)
    if source=="new":
        with ZipFile(RAW/NEW) as z, z.open("final_dataset.csv") as f:
            df = pd.read_csv(f,usecols=["url","label"],keep_default_na=False)
        labels = df.label
    elif source=="old":
        df = pd.read_csv(RAW/"malicious_phish.csv",usecols=["url","type"],keep_default_na=False)
        labels = df.type.map({"benign":0,"phishing":1})
    else:
        df = pd.read_csv(RAW/"webpage.csv",usecols=["url","status"],keep_default_na=False)
        labels = df.status.map({"legitimate":0,"phishing":1})
    for url,y in zip(df.url,labels):
        if pd.isna(y):
            continue
        try:
            _,norm,_,port = parse_input(url)
        except ValueError:
            continue
        host,_,rest = split_host(norm)
        if host in groups and port is None:
            yield groups[host],host,rest,int(y)


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    seen = {}
    for source in ("uci","old","new","mendeley"):
        df = pd.DataFrame(entries(source), columns=["split","host","rest","target"])
        df["group"] = df.host.map(approx_etld1)
        df = df[~df.group.isin(seen)].copy()
        # A group may only occur in one partition, even after IDNA normalization.
        for k in ("train","val","test"):
            selected = df.split.eq(k)
            df = df[~(selected & df.group.isin(seen))]
            seen.update(dict.fromkeys(df.loc[df.split==k,"group"],k))
        df["landing"] = df.rest.str.strip("/").isin(["","?"])
        for kind,part in df.groupby("landing"):
            key = ["host"] if kind else ["host","rest"]
            part = part.drop_duplicates(key+["target"])
            part = part[~part.duplicated(key,keep=False)].copy()
            if not kind:
                # Avoid counting hundreds of URLs from the same host.
                part = part.groupby("host",sort=False).head(3).copy()
                part[list(PATH_LABELS)] = pd.DataFrame([path_counts(r) for r in part.rest],index=part.index)
            part = part.drop(columns=["rest","landing"])
            part["source"] = source
            scope = "home" if kind else "path"
            print(source,scope,part.groupby(["split","target"]).size().to_dict(),flush=True)
            part.to_csv(OUT/f"{source}_{scope}.csv",index=False)


if __name__=="__main__":
    prepare()
