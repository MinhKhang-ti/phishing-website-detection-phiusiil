"""Chapter 6. Retrieve reference cases for offline review, never visit their URLs."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
from sklearn.preprocessing import StandardScaler, normalize


def top_five(reference, queries):
    # Columns are numerical URL features only. Fit the transformation on references.
    scaler = StandardScaler().fit(np.log1p(reference))
    gallery = normalize(scaler.transform(np.log1p(reference)))
    vectors = normalize(scaler.transform(np.log1p(queries)))
    for start in range(0, len(vectors), 32):
        for scores in vectors[start:start + 32] @ gallery.T:
            # Stable tie break follows the seeded order of the reference set.
            cutoff = np.partition(scores, -5)[-5]
            candidates = np.flatnonzero(scores >= cutoff)
            order = candidates[np.argsort(-scores[candidates], kind="stable")[:5]]
            yield order, scores[order]


def evaluate_recommendations(con, df, columns):
    gallery = (df[df.split == "train"].sample(frac=1, random_state=42)
               .drop_duplicates("domain_id"))
    val = df[df.split == "val"]
    sample = val.sample(n=1000, random_state=42)
    # Supplement the random sample for a separate stress test. Rank each case once.
    hard = val[(val.homepage == 1) & (val.target == 1)]
    queries = val.loc[sample.index.union(hard.index)]
    sample_ids = set(sample.id)
    ids = gallery.id.to_numpy()
    rows = []
    for q, (indices, scores) in zip(queries.id, top_five(gallery[columns], queries[columns]), strict=True):
        for rank, (idx, score) in enumerate(zip(indices, scores), 1):
            rows.append((int(q), int(q in sample_ids), rank, int(ids[idx]), float(score)))
    con.executemany("INSERT INTO recommendations VALUES (?,?,?,?,?)", rows)
    invalid = con.execute("""
        SELECT r.query_id FROM recommendations r
        JOIN cases q ON r.query_id=q.id JOIN cases c ON r.reference_id=c.id
        GROUP BY r.query_id HAVING COUNT(DISTINCT c.domain_id) <> 5
          OR SUM(q.split <> 'val' OR c.split <> 'train' OR q.domain_id=c.domain_id)>0
    """).fetchone()
    if invalid or len(rows) != len(queries) * 5:
        raise ValueError("Invalid reference set")
    precision, hard_precision = con.execute("""
        SELECT AVG(CASE WHEN in_sample=1 THEN q.target=c.target END),
               AVG(CASE WHEN q.target=1 AND q.homepage=1 THEN c.target END)
        FROM recommendations r
        JOIN cases q ON r.query_id=q.id JOIN cases c ON r.reference_id=c.id
    """).fetchone()
    p, g = float(sample.target.mean()), float(gallery.target.mean())
    return dict(gallery=len(gallery), queries=len(sample), precision_at_5=precision,
                hard_queries=len(hard), hard_precision_at_5=hard_precision,
                expected_random_precision=p*g+(1-p)*(1-g), query_positive_rate=p,
                gallery_positive_rate=g)


def show(query_id):
    db = Path(__file__).resolve().parents[1] / "data" / "processed" / "phiusiil.sqlite"
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as con:
        if query_id is None:
            query_id = con.execute("SELECT MIN(query_id) FROM recommendations").fetchone()[0]
        rows = con.execute("""
            SELECT r.rank, c.id, ROUND(r.cosine,5), c.url_length, c.homepage, c.target
            FROM recommendations r JOIN cases c ON c.id=r.reference_id
            WHERE r.query_id=? ORDER BY r.rank
        """, (query_id,)).fetchall()
        if not rows:
            raise SystemExit("Choose a query_id from the recommendations table.")
        print("Validation query (id, URL length, www homepage):",
              con.execute("SELECT id,url_length,homepage FROM cases WHERE id=?", (query_id,)).fetchone())
        print("Rank | Train ID | Cosine | URL length | www homepage | Reference label (1=phishing)")
        for row in rows:
            print(*row, sep=" | ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query-id", type=int)
    show(parser.parse_args().query_id)
