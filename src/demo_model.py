"""Offline presentation models. Train and serve with the same string features."""
from collections import Counter
from functools import lru_cache
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlsplit
import json
import math
import re
import sqlite3

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import confusion_matrix, precision_recall_curve
from sklearn.preprocessing import StandardScaler, normalize
from threadpoolctl import threadpool_limits

from phase3_cleaning_split import normalize_url, approx_etld1, RAW_CSV
from popularity import ranks, SNAPSHOT, DATE, DIGEST, RECENT_DB, RECENT
from scope_features import SCOPED, domain_matrix, path_counts, validate_counts
from subdomains import score_home, rules, DIGEST as PSL_DIGEST

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "models/demo.joblib"
CANDIDATE = ROOT / "models/external.joblib"
POPULARITY = ROOT / "models/popularity.joblib"
PREVIEW = ROOT / "models/preview_2026.joblib"
PROCESSED = ROOT / "data/processed"
LABELS = [
    "Độ dài tên miền", "Số nhãn tên miền", "Nhãn dài nhất", "Độ dài hậu tố",
    "Số chữ số", "Tỷ lệ chữ số", "Số dấu gạch ngang", "Địa chỉ IP",
    "Số ký tự khác nhau", "Entropy ký tự", "Dãy số dài nhất", "Dãy chữ dài nhất",
    "Tỷ lệ nguyên âm", "Tên miền Punycode", "Độ dài URL chuẩn hóa",
    "Độ dài phần sau tên miền", "Số ký tự đặc biệt sau tên miền",
]
WIDTHS = {"host": 14, "url": 17}


def parse_input(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 4096:
        raise ValueError("Nhập đường dẫn dài từ 1 đến 4.096 ký tự.")
    text = text.strip()
    if re.search(r"[\s\x00-\x1f\x7f\\]", text) or text.startswith("//"):
        raise ValueError("URL không được chứa khoảng trắng hoặc dấu gạch chéo ngược.")
    if "://" not in text:
        text = "https://" + text
    try:
        p = urlsplit(text)
        host = (p.hostname or "").rstrip(".").encode("idna").decode("ascii").lower()
        port = p.port
        if p.scheme not in ("http", "https") or not host or len(host) > 253 or port == 0:
            raise ValueError()
        if p.username is not None:
            raise ValueError()
        try:
            ip_address(host)
        except ValueError:
            if ("." not in host or host.split(".")[-1].isdigit() or
                    not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", s)
                            for s in host.split("."))):
                raise ValueError() from None
    except (UnicodeError, ValueError):
        raise ValueError("Cần URL HTTP hoặc HTTPS có tên miền hợp lệ, không chứa thông tin đăng nhập.") from None
    authority = f"[{host}]" if ":" in host else host
    if port:
        authority += f":{port}"
    # Neither fragments nor query contents are returned to the UI or written to disk.
    value = p._replace(netloc=authority, fragment="").geturl()
    return host, normalize_url(value), p.scheme, port


@lru_cache(maxsize=20000)
def host_features(host):
    labels = host.split(".")
    n = max(1, len(host))
    counts = Counter(host)
    digits = sum(ch.isdigit() for ch in host)
    entropy = -sum((v/n)*math.log2(v/n) for v in counts.values())
    return (len(host), len(labels), max(map(len, labels)), len(labels[-1]), digits,
            digits/n, host.count("-"), int(bool(re.fullmatch(r"\d+(?:\.\d+){3}|.*:.*", host))),
            len(counts), entropy, max(map(len, re.findall(r"\d+", host)), default=0),
            max(map(len, re.findall("[a-z]+", host)), default=0),
            sum(ch in "aeiou" for ch in host)/n, int("xn--" in host))


def split_host(norm):
    # The stored Phase 3 key has already removed scheme, www. and trailing slashes.
    norm = norm.split("#", 1)[0].rstrip("/")
    authority = re.split(r"[/?]", norm, maxsplit=1)[0]
    host = authority.rsplit("@", 1)[-1]
    host = host[1:].split("]")[0] if host.startswith("[") else host.split(":")[0]
    if not host.isascii():
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError:
            pass
    rest = norm[len(authority):]
    return host.rstrip("."), norm, rest


def features(norm):
    host, norm, rest = split_host(norm)
    return host_features(host) + (len(norm), len(rest), sum(not ch.isalnum() for ch in rest))


EXTRA = ["Độ dài nhãn trước hậu tố", "Số chữ số trong nhãn này", "Độ dài tiền tố",
         "Chữ số trong tiền tố", "Gạch ngang trong tiền tố", "Độ dài nhãn đầu",
         "Mã hậu tố học từ train"]


def extended_features(host, vocabulary):
    parts = host.split(".")
    root = parts[-2] if len(parts) > 1 else ""
    prefix = ".".join(parts[:-2])
    return (len(root), sum(ch.isdigit() for ch in root), len(prefix),
            sum(ch.isdigit() for ch in prefix), prefix.count("-"), len(parts[0]),
            vocabulary.get(parts[-1], 0))


def choose_threshold(y, score):
    precision, recall, thresholds = precision_recall_curve(y, score)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    return float(thresholds[np.argmax(f1[:-1])])


def decision_bounds(y, scores, target=.90):
    """Choose one review interval on validation, before evaluating test URLs."""
    precision, recall, cutoffs = precision_recall_curve(y, scores)
    # Low only below the recall cutoff. High only at or above the precision cutoff.
    lower = cutoffs[recall[:-1] >= target]
    upper = cutoffs[precision[:-1] >= target]
    if not len(lower) or not len(upper):
        raise ValueError("Cannot meet the requested validation targets")
    low, high = float(lower.max()), float(upper.min())
    if low > high:
        raise ValueError("Overlapping decision regions, review the validation targets")
    return dict(low=low, high=high, target=target)


def decide(host_score, bounds):
    """The same score and validation thresholds apply to every valid input."""
    if host_score < bounds["low"]:
        return "low"
    if host_score >= bounds["high"]:
        return "high"
    return "review"


def host_vectors(scaler, matrix):
    return normalize(scaler.transform(np.log1p(matrix[:, :WIDTHS["host"]]))).astype("float32")


def host_scores(bundle, matrix, hosts, rank_values=None):
    x = matrix[:, :WIDTHS["host"]]
    vocab = bundle.get("vocabulary")
    if vocab:
        x = np.column_stack((x, [extended_features(h, vocab) for h in hosts]))
    if bundle.get("snapshot"):
        if rank_values is None:
            rank_values = ranks(approx_etld1(h) for h in hosts)
        x = np.column_stack((x, rank_values))
    score = bundle["models"]["host"].predict_proba(x)[:, 1]
    if bundle.get("text_model") is not None:
        score = (score + bundle["text_model"].predict_proba(hosts)[:, 1]) / 2
    return score


def evaluate_demo(bundle, test):
    # Replay original strings through the UI parser. Exclude rejected inputs explicitly.
    raw = pd.read_csv(RAW_CSV, usecols=["URL"], keep_default_na=False)
    lookup = raw.set_index(raw.URL.map(normalize_url)).URL
    urls = lookup[~lookup.index.duplicated()].loc[test.url_norm]
    rows, labels, hosts = [], [], []
    groups = set(bundle["groups"])
    for url, label in zip(urls, test.target, strict=True):
        try:
            host, norm, _, _ = parse_input(url)
        except ValueError:
            continue
        if approx_etld1(host) in groups:
            raise ValueError("Unexpected domain overlap after parsing")
        rows.append(features(norm))
        hosts.append(split_host(norm)[0])
        labels.append(int(label))
    matrix = np.asarray(rows, dtype=float)
    scores = host_scores(bundle, matrix, hosts)
    bounds = bundle["report"]["bounds"]
    counts = {key: [0, 0] for key in ("low", "review", "high")}
    for i, label in enumerate(labels):
        verdict = decide(scores[i], bounds)
        counts[verdict][label] += 1
    policy = "host_" + bundle["report"]["selected"] + "_v1" if "selected" in bundle["report"] else "host_model"
    return dict(policy=policy, accepted=len(rows), rejected=len(test)-len(rows), labels=["legitimate", "phishing"],
                counts=counts)


@threadpool_limits.wrap(limits=4)
def train(use_popularity=False):
    frames, matrices = {}, {}
    for split in ("train", "val", "test"):
        frame = pd.read_csv(PROCESSED / f"{split}.csv", usecols=["url_norm", "etld1", "target"],
                            keep_default_na=False)
        frames[split] = frame
        matrices[split] = np.asarray([features(v) for v in frame.url_norm], dtype=float)
    train_df = frames["train"]
    if any(set(train_df.etld1) & set(frames[s].etld1) for s in ("val", "test")):
        raise ValueError("Overlapping domain groups")
    report = {"sizes": {s: len(f) for s, f in frames.items()}, "models": {}}
    models = {}
    predictions = {}
    extra = {}
    if use_popularity or CANDIDATE.exists():
        candidate = joblib.load(POPULARITY if use_popularity else CANDIDATE)
        study = candidate["report"]
        name = study["selected_on_validation"]
        winner = study["experiments"][name]
        report.update(selected=name, bounds=winner["bounds"], host_train=winner["rows"],
                      host_val=winner["uci_val"]["n"], ngrams=study["ngram_count"] if candidate["text_model"] is not None else 0)
        if use_popularity:
            report["host_val"] += winner["val"]["n"]
            report["reference"] = "blend"
        report["comparison"] = {
            k: {variant: r[k] for variant, r in study["experiments"].items()}
            for k in ("uci_test", "test", "webpage")
        }
        extra = {k: candidate[k] for k in ("text_model", "vocabulary", "percentiles")}
        if name == "rank_adjusted":
            if (study["snapshot"],study["date"],study["sha256"]) != (SNAPSHOT,DATE,DIGEST):
                raise ValueError("Ranking version mismatch")
            extra["snapshot"] = SNAPSHOT
            report["popularity"] = dict(snapshot=SNAPSHOT, date=DATE, train_ranked=study["train_ranked"])
        models["host"] = candidate["model"]
        score = host_scores(dict(models=models, **extra), matrices["test"],
                            [split_host(v)[0] for v in frames["test"].url_norm])
        predictions["host"] = score >= winner["threshold"]
        m = winner["uci_test"]
        report["models"]["host"] = dict(features=winner["width"], threshold=winner["threshold"],
                                       **{k: m[k] for k in ("tp","fn","fp","tn","precision","recall","f1")})
        expected = [m[k] for k in ("tn","fp","fn","tp")]
        if confusion_matrix(frames["test"].target, predictions["host"]).ravel().tolist() != expected:
            raise ValueError("Rebuild external study for the current data")
    for key, width in WIDTHS.items():
        if key in models:
            continue
        clf = HistGradientBoostingClassifier(max_iter=150, min_samples_leaf=30, max_leaf_nodes=63,
                                             random_state=42).fit(matrices["train"][:, :width], train_df.target)
        validation_scores = clf.predict_proba(matrices["val"][:, :width])[:, 1]
        threshold = choose_threshold(frames["val"].target, validation_scores)
        if key == "host":
            report["bounds"] = decision_bounds(frames["val"].target, validation_scores)
        pred = clf.predict_proba(matrices["test"][:, :width])[:, 1] >= threshold
        predictions[key] = pred
        tn, fp, fn, tp = map(int, confusion_matrix(frames["test"].target, pred).ravel())
        report["models"][key] = dict(features=width, threshold=threshold, tp=tp, fn=fn, fp=fp, tn=tn,
                                     f1=2*tp/(2*tp+fp+fn), recall=tp/(tp+fn), precision=tp/(tp+fp))
        models[key] = clf
    report["disagreements"] = int((predictions["url"] != predictions["host"]).sum())
    gallery = train_df.sample(frac=1, random_state=42).drop_duplicates("etld1")
    refs = matrices["train"][gallery.index, :WIDTHS["host"]]
    scaler = StandardScaler().fit(np.log1p(refs))
    report["gallery"] = len(gallery)
    bundle = dict(models=models, report=report, scaler=scaler,
                  vectors=normalize(scaler.transform(np.log1p(refs))).astype("float32"),
                  ids=gallery.index.to_numpy()+1, groups=gallery.etld1.to_numpy(dtype=str),
                  targets=gallery.target.to_numpy(), lengths=refs[:, 0].astype(int),
                  ranges=np.percentile(matrices["train"], [5, 50, 95], axis=0), **extra)
    if extra:
        bundle["ranges"][:, :14] = extra["percentiles"][:, :14]
    report["demo"] = evaluate_demo(bundle, frames["test"])
    ARTIFACT.parent.mkdir(exist_ok=True)
    joblib.dump(bundle, ARTIFACT, compress=3)
    summary = json.dumps(report, indent=2)
    (ROOT / "reports/logs/demo_metrics.json").write_text(summary + "\n", encoding="utf-8")
    print(report["demo"])


class Scanner:
    def __init__(self):
        self.data = joblib.load(ARTIFACT)
        self.report = self.data["report"]
        self.scoped = joblib.load(SCOPED) if SCOPED.is_file() else None
        if self.scoped:
            if self.scoped["snapshots"] != (SNAPSHOT,RECENT):
                raise ValueError("Rebuild scoped models with the matching Tranco snapshots")
            ranks([])
            ranks([],RECENT_DB,RECENT)
            study = self.scoped["report"]
            if study["home"].get("subdomains",{}).get("psl_sha256") != PSL_DIGEST or "subdomain" not in self.scoped:
                raise ValueError("Rebuild the subdomain model with src/train_scopes.py")
            rules()
            if "parent_weights" not in self.scoped["subdomain"]:
                raise ValueError("Rebuild the parent weights with src/train_scopes.py")
            self.report = dict(legacy=self.report, scopes=study, gallery=self.report["gallery"],
                               bounds=study["home"]["bounds"],demo=dict(policy="homepage_path_v2_1"),
                               models={("host" if k=="home" else k):dict(features=v["features"],bounds=v["bounds"])
                                       for k,v in study.items()})
        self.preview = None
        if PREVIEW.exists() and RECENT_DB.exists():
            self.preview = joblib.load(PREVIEW)
            if self.preview["snapshot"] != RECENT:
                raise ValueError("Rebuild the 2026 preview with the pinned ranking")
            ranks([], RECENT_DB, RECENT)
            self.report["infrastructure"] = self.preview["summary"]
        if self.data.get("snapshot"):
            if self.data["snapshot"] != SNAPSHOT:
                raise ValueError("Incompatible model and ranking")
            try:
                ranks([])
            except sqlite3.Error as exc:
                raise RuntimeError("Không đọc được bảng Tranco. Giải nén đủ bộ demo hoặc chạy src/popularity.py.") from exc

    @threadpool_limits.wrap(limits=2)
    def scan(self, text, path_values=None):
        if isinstance(text,str) and "://" in text and not re.match(r"^[a-z][a-z0-9+.-]*://",text.strip(),re.I):
            text = "https://" + text.strip()
        host, norm, scheme, _ = parse_input(text)
        row = np.asarray([features(norm)], dtype=float)
        # Both models see the same normalized input as in training. The full URL
        # model is retained as a diagnostic of the dataset's collection bias.
        normalized_host = split_host(norm)[0]
        rank_key = approx_etld1(normalized_host)
        rank_values = ranks([rank_key]) if self.scoped or self.data.get("snapshot") else None
        recent = ranks([rank_key],RECENT_DB,RECENT) if self.scoped or self.preview else None
        path_result = None
        detail = {}
        if self.scoped:
            matrix = domain_matrix([normalized_host],self.scoped["vocabulary"],rank_values,recent)
            estimates, matrix, detail = score_home(self.scoped,[normalized_host],matrix)
            scores = dict(host=float(estimates[0]))
            counts = path_counts(split_host(norm)[2])
            if path_values is not None:
                if counts is not None:
                    raise ValueError("Chỉ gửi một nguồn đặc trưng đường dẫn.")
                counts = validate_counts(path_values)
            if counts is not None:
                p = float(self.scoped["path"].predict_proba([counts])[0,1])
                limits = self.report["scopes"]["path"]["bounds"]
                path_result = dict(score=p, verdict=decide(p,limits),bounds=limits)
        else:
            scores = dict(host=float(host_scores(self.data, row, [normalized_host], rank_values)[0]),
                          url=float(self.data["models"]["url"].predict_proba(row)[0, 1]))
        vector = host_vectors(self.data["scaler"], row)
        similarities = self.data["vectors"] @ vector[0]
        group = approx_etld1(host) if ":" not in host else host
        similarities[self.data["groups"] == group] = -2
        order = np.argsort(-similarities, kind="stable")[:5]
        cases = [dict(id=int(self.data["ids"][i]), similarity=float(np.clip(similarities[i], -1, 1)),
                      target=int(self.data["targets"][i]), length=int(self.data["lengths"][i])) for i in order]
        verdict = decide(scores["host"], self.report["bounds"])
        if self.scoped:
            names = LABELS[:14]+EXTRA+["Hạng gốc 2019","Hạng gốc 2026","Hạng miền cha 2019","Hạng miền cha 2026"]
            values = [dict(name=k, value=round(float(v),4) if np.isfinite(v) else None,
                           low=float(lo),median=float(mid),high=float(hi))
                      for k,v,lo,mid,hi in zip(names,matrix[0],*self.scoped["percentiles"],strict=True)]
            values[20].update(categorical=True, median=None, low=None, high=None)
        else:
            values = self.legacy_values(row,normalized_host,rank_values)
        preview = None
        if self.preview:
            score = float(host_scores(self.preview, row, [normalized_host], recent)[0])
            preview = dict(score=score, rank=int(recent[0]) if np.isfinite(recent[0]) else None,
                           date=RECENT[1], verdict=decide(score, self.preview["bounds"]))
        nearest = similarities >= similarities[order[-1]]
        return dict(host=host, scheme=scheme, verdict=verdict, bounds=self.report["bounds"], scores=scores, preview=preview,
                    scope="domain", path=path_result, subdomain=detail.get(0),
                    policy=self.report["demo"]["policy"], cases=cases, values=values,
                    neighbors=dict(total=int(nearest.sum()),phishing=int(self.data["targets"][nearest].sum())))

    def legacy_values(self,row,normalized_host,rank_values):
        values = [dict(name=name, value=round(float(v), 4), low=round(float(lo), 4),
                       median=round(float(mid), 4), high=round(float(hi), 4))
                  for name, v, lo, mid, hi in zip(LABELS, row[0], *self.data["ranges"], strict=True)]
        if self.data.get("vocabulary"):
            additional = extended_features(normalized_host, self.data["vocabulary"])
            values[14:14] = [dict(name=name, value=v, low=lo, median=mid, high=hi)
                             for name, v, lo, mid, hi in zip(EXTRA, additional,
                                                             *self.data["percentiles"][:, 14:21], strict=True)]
            values[20].update(categorical=True, median=None, low=None, high=None)
        if rank_values is not None:
            lo, mid, hi = self.data["percentiles"][:, 21]
            rank = int(rank_values[0]) if np.isfinite(rank_values[0]) else None
            values.insert(21, dict(name=f"Hạng Tranco ({DATE})", value=rank, low=lo, median=mid, high=hi))
        return values


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--popularity", action="store_true", help="Use the multi-source experiment")
    train(use_popularity=parser.parse_args().popularity)
