"""Offline public suffix resolution for subdomain scoring. No network or browser access."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.sparse import hstack

from popularity import ranks, RECENT, RECENT_DB

PSL = Path(__file__).parent / "psl/public_suffix_list.dat"
DIGEST = "3a2e10e573625dab5489812711b874c05a115ac2471bf90776e45561e8f52e8a"


@lru_cache(maxsize=1)
def rules():
    # OpenJDK stores one ZIP entry per TLD. 0 = ICANN and 1 = private.
    if sha256(PSL.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected public suffix snapshot")
    result = [set(), set()]
    with ZipFile(PSL) as z:
        for name in z.namelist():
            for row in z.read(name).splitlines():
                if row:
                    result[row[0]].add(row[1:].decode().encode("idna").decode())
    return result


def parts(host):
    """Return prefix, registrable parent (ICANN) and presence of a private suffix."""
    if ":" in host or host.rsplit(".", 1)[-1].isdigit():
        return "", host, False
    public, private = rules()
    labels = host.split(".")
    width = 1
    shared = False
    for i in range(len(labels)):
        tail = ".".join(labels[i:])
        wildcard = "*." + ".".join(labels[i+1:])
        if "!" + tail in public:
            width = len(labels)-i-1
            break
        if tail in private or wildcard in private:
            shared = True
        if tail in public or wildcard in public:
            width = len(labels)-i
            break
    return ".".join(labels[:-width-1]), ".".join(labels[-width-1:]), shared


def inputs(matrix, parsed, counts, training=False):
    """Build the same numeric and lexical inputs for training and inference."""
    from demo_model import host_features
    parents = [parent for _, parent, _ in parsed]
    features = matrix.copy()
    features[:, 21:23] = np.nan
    features[:, 23] = ranks(parents)
    features[:, 24] = ranks(parents, RECENT_DB, RECENT)
    extra, strings = [], []
    for prefix, parent, private in parsed:
        # Each train host is unique. Leave its own occurrence out of the count.
        others = counts.get(prefix, 0) - int(training)
        extra.append((*host_features(prefix), *host_features(parent), others,
                      len(prefix)/len(parent), int(private)))
        strings.append(f"^{prefix}$ |{parent}|")
    return np.column_stack((features, extra)), strings


def inherit(bundle, details, scores, matrix):
    """Only reconsider uncertain single-label children. Never cascade to a grandparent."""
    from scope_features import domain_matrix
    from phase3_cleaning_split import approx_etld1
    low, high = (bundle["report"]["home"]["bounds"][k] for k in ("low","high"))
    weights = bundle["subdomain"]["parent_weights"]
    candidates = []
    for i, row in details.items():
        prefix, parent = row["prefix"], row["parent"]
        if (low <= scores[i] < high and not row["private"] and prefix.isalpha()
                and max(row["structure"], row["characters"]) < high
                and (matrix[i,23:25] <= 10_000).all() and approx_etld1(parent)==parent
                and prefix in weights):
            candidates.append(i)
    if not candidates:
        return
    parents = [details[i]["parent"] for i in candidates]
    parent_x = domain_matrix(parents, bundle["vocabulary"], matrix[candidates,23], matrix[candidates,24])
    parent_scores = bundle["home"].predict_proba(parent_x)[:,1]
    for i, risk in zip(candidates, parent_scores, strict=True):
        if risk < low:
            row = details[i]
            weight = weights[row["prefix"]]
            row.update(base=float(scores[i]), parent_score=float(risk), parent_weight=weight)
            scores[i] += weight * (risk - scores[i])


def split_matrix(model, rows, *, fit=False):
    """Separate vocabularies and normalization, even for identical character grams."""
    prefix = [f"^{p}$" for p, _, _ in rows]
    parent = [f"|{g}|" for _, g, _ in rows]
    def transform(vectorizer, texts):
        return vectorizer.fit_transform(texts) if fit else vectorizer.transform(texts)
    return hstack([transform(model["prefix"], prefix), transform(model["parent"], parent)],
                  format="csr")


def compare_lexical(bundle, details, features, weights):
    """Score a diagnostic in isolation, including its own inheritance decision."""
    model = bundle["subdomain"]["split"]
    indices = [i for i, row in details.items()
               if not row["private"] and (features[i,23:25] <= 10_000).all()]
    if not indices:
        return
    rows = [(details[i]["prefix"], details[i]["parent"], False) for i in indices]
    chars = model["linear"].predict_proba(split_matrix(model, rows))[:,1]
    tree = np.array([details[i]["structure"] for i in indices])
    for i,c in zip(indices, chars, strict=True):
        details[i]["split"] = dict(characters=float(c), scores={})
    for weight in weights:
        trial = {j:dict(prefix=p, parent=g, private=False, structure=tree[j], characters=chars[j])
                 for j,(p,g,_) in enumerate(rows)}
        scores = (1-weight)*tree + weight*chars
        inherit(bundle, trial, scores, features[indices])
        for i,v in zip(indices, scores, strict=True):
            details[i]["split"]["scores"][str(weight)] = float(v)


def score_home(bundle, hosts, matrix, *, trial_weights=(1/3,.30)):
    """Route only real subdomains to the specialist. Preserve the v1 root predictor."""
    parsed = [parts(h) for h in hosts]
    idx = np.array([i for i, (p, _, _) in enumerate(parsed) if p], dtype=int)
    scores = np.empty(len(parsed))
    root = np.ones(len(parsed), dtype=bool)
    root[idx] = False
    if root.any():
        scores[root] = bundle["home"].predict_proba(matrix[root])[:, 1]
    details = {}
    if len(idx):
        model = bundle["subdomain"]
        rows = [parsed[i] for i in idx]
        x, text = inputs(matrix[idx], rows, model["counts"])
        tree = model["tree"].predict_proba(x)[:, 1]
        chars = model["linear"].predict_proba(model["tfidf"].transform(text))[:, 1]
        scores[idx] = (2*tree + chars)/3
        matrix = matrix.copy()
        matrix[idx] = x[:, :matrix.shape[1]]
        for i, (prefix, parent, private), t, c in zip(idx, rows, tree, chars, strict=True):
            details[i] = dict(prefix=prefix, parent=parent, private=private,
                              structure=float(t), characters=float(c))
        if "parent_weights" in model:
            inherit(bundle, details, scores, matrix)
        if "split" in model and trial_weights:
            compare_lexical(bundle, details, matrix, trial_weights)
    return scores, matrix, details
