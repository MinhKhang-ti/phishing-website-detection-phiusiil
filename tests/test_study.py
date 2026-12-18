"""Integration checks after running the quick study in README."""
import json
import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class StudyChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db = ROOT / "data/processed/phiusiil.sqlite"
        if not db.is_file():
            raise FileNotFoundError("Run src/phase8_bias_study.py first")
        cls.con = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
        cls.addClassCleanup(cls.con.close)
        cls.report = json.loads((ROOT / "reports/logs/phase8_bias_study.json").read_text(encoding="utf-8"))

    def test_groups_and_sizes(self):
        self.assertEqual(dict(self.con.execute("SELECT split,COUNT(*) FROM cases GROUP BY split")),
                         {"train": 165529, "val": 33108, "test": 33110})
        self.assertIsNone(self.con.execute("""
            SELECT domain_id FROM cases GROUP BY domain_id HAVING MIN(split)<>MAX(split)
        """).fetchone())
        self.assertEqual(self.con.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_ablation(self):
        features = {k: set(json.loads(v)) for k, v in self.con.execute("SELECT name, features FROM variants")}
        self.assertEqual(len(features["url17"]), 17)
        self.assertEqual(features["url19"], features["url17"] | {"TLDLegitimateProb", "URLCharProb"})
        self.assertEqual(features["url17_sim"], features["url17"] | {"URLSimilarityIndex"})
        self.assertFalse(features["url17"] & {"target", "label", "id", "domain_id", "homepage",
                                            "TLDLegitimateProb", "URLCharProb", "URLSimilarityIndex"})

    def test_sql_metrics(self):
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM predictions").fetchone()[0], 4 * 33110)
        for row in self.report["metrics"]:
            if row["cohort"] != "all":
                continue
            scores = self.con.execute("SELECT target,predicted FROM test_scores WHERE model=?", (row["model"],)).fetchall()
            self.assertEqual(len(scores), 33110)
            for name, pair in zip(["tn", "fp", "fn", "tp"], [(0,0), (0,1), (1,0), (1,1)]):
                self.assertEqual(row[name], scores.count(pair))
            self.assertAlmostEqual(row["f1_phish"], 2*row["tp"]/(2*row["tp"]+row["fp"]+row["fn"]))

    def test_homepage(self):
        hits = dict(self.con.execute("""
            SELECT model,SUM(predicted) FROM test_scores WHERE homepage=1 AND target=1 GROUP BY model
        """))
        self.assertEqual(hits, {"format_rule": 0, "url17": 74, "url19": 76, "url17_sim": 116})
        self.assertEqual(self.con.execute("""
            SELECT COUNT(*) FROM cases WHERE split='test' AND target=1 AND homepage=1
        """).fetchone()[0], 119)

    def test_recommendations(self):
        self.assertIsNone(self.con.execute("""
            SELECT query_id FROM recommendations r
            JOIN cases q ON q.id=r.query_id JOIN cases c ON c.id=r.reference_id
            GROUP BY query_id HAVING COUNT(DISTINCT c.domain_id)<>5
              OR SUM(q.split<>'val' OR c.split<>'train' OR c.domain_id=q.domain_id)>0
              OR MAX(ABS(cosine))>1.00000001
        """).fetchone())
        self.assertIsNone(self.con.execute("""
            SELECT a.query_id FROM recommendations a JOIN recommendations b
            ON a.query_id=b.query_id AND a.rank+1=b.rank WHERE a.cosine<b.cosine
        """).fetchone())
        n, matches, hard_n, hard_matches = self.con.execute("""
            SELECT SUM(in_sample), SUM(in_sample*(q.target=c.target)),
                   SUM(q.target*q.homepage), SUM(q.target*q.homepage*c.target)
            FROM recommendations r JOIN cases q ON q.id=r.query_id JOIN cases c ON c.id=r.reference_id
        """).fetchone()
        self.assertEqual((n, hard_n), (5000, 520))
        self.assertAlmostEqual(matches/n, self.report["retrieval"]["precision_at_5"])
        self.assertAlmostEqual(hard_matches/hard_n, self.report["retrieval"]["hard_precision_at_5"])
