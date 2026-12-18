"""Offline popularity signal. Only the build command contacts Tranco."""
from contextlib import closing
import csv
from hashlib import sha256
from pathlib import Path
import sqlite3
from urllib.request import urlopen

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = "JLPY"
DATE = "2019-12-31"
DIGEST = "b20cbc25e13a118d2cbbec9263a8f9a96b274c5f2a202c7181ad0a196962b795"
URL = f"https://tranco-list.eu/download/{SNAPSHOT}/1000000"
CSV = ROOT / f"data/raw/tranco_{SNAPSHOT}.csv"
DB = ROOT / f"data/processed/tranco_{SNAPSHOT}.sqlite"
RECENT_DB = ROOT / "data/processed/tranco_N4J7W.sqlite"
RECENT = ("N4J7W", "2026-12-17", "36a78722d6e98435ca5876fb24063ba1f7cec06b1052ba0be402d05145cc968a")


def build():
    if not CSV.exists():
        with urlopen(URL, timeout=90) as response:
            data = response.read(26_000_000)
        if sha256(data).hexdigest() != DIGEST:
            raise ValueError("Unexpected Tranco download")
        CSV.parent.mkdir(parents=True, exist_ok=True)
        CSV.write_bytes(data)
    if sha256(CSV.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Tranco CSV checksum mismatch")
    build_snapshot(CSV, DB, (SNAPSHOT, DATE, DIGEST))


def build_snapshot(source, output, metadata):
    if sha256(source.read_bytes()).hexdigest() != metadata[2]:
        raise ValueError("Ranking CSV checksum mismatch")
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(".building")
    with closing(sqlite3.connect(temp)) as db, source.open(encoding="utf-8", newline="") as f:
        db.executescript("""
            DROP TABLE IF EXISTS domain_popularity;
            DROP TABLE IF EXISTS snapshot;
            CREATE TABLE domain_popularity (
                domain TEXT PRIMARY KEY, rank INTEGER NOT NULL CHECK(rank BETWEEN 1 AND 1000000)
            ) WITHOUT ROWID;
            CREATE TABLE snapshot (id TEXT PRIMARY KEY, day TEXT, sha256 TEXT);
        """)
        db.executemany("INSERT INTO domain_popularity(rank,domain) VALUES(?,?)", csv.reader(f))
        if db.execute("SELECT COUNT(*) FROM domain_popularity").fetchone()[0] != 1_000_000:
            raise ValueError("Incomplete ranking")
        db.execute("INSERT INTO snapshot VALUES(?,?,?)", metadata)
        db.commit()
    temp.replace(output)
    print(output)


def ranks(groups, path=DB, metadata=(SNAPSHOT, DATE, DIGEST)):
    """Look up approximate registrable domains. Unknown ranks are missing values."""
    groups = list(groups)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        if db.execute("SELECT id, day, sha256 FROM snapshot").fetchone() != metadata:
            raise ValueError("Wrong ranking database. Run python src/popularity.py")
        cache = {}
        for group in dict.fromkeys(groups):
            row = db.execute("SELECT rank FROM domain_popularity WHERE domain=?", (group,)).fetchone()
            cache[group] = row[0] if row else np.nan
        return np.asarray([cache[group] for group in groups], dtype=float)


if __name__ == "__main__":
    build()
