import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from demo_model import ARTIFACT, Scanner
from popularity import DB, ranks
from popularity_study import LOG, TEST, VAL, calibrate


class PopularityTests(unittest.TestCase):
    def test_multi_source_cutoffs(self):
        # Non-overlapping score ranges and unequal source sizes.
        a = (np.array([0, 0, 1, 1]), np.array([.1, .4, .3, .9]))
        b = (np.array([0, 1]), np.array([.2, .8]))
        t, bounds = calibrate([a, b])
        self.assertEqual(bounds["low"], .3)
        self.assertEqual(bounds["high"], .8)
        self.assertEqual((t, bounds), calibrate([a, tuple(np.tile(z, 10) for z in b)]))

    @unittest.skipUnless(DB.exists(), "build the Tranco snapshot")
    def test_sql_ranking(self):
        rank = ranks(["example.invalid", "google.com", "example.invalid"])
        self.assertTrue(np.isnan(rank[[0,2]]).all())
        self.assertEqual(rank[1], 1)

    @unittest.skipUnless(ARTIFACT.exists() and DB.exists(), "build the demo")
    def test_missing_is_not_a_dummy_rank(self):
        scanner = Scanner()
        if not scanner.report.get("legacy", scanner.report).get("popularity"):
            self.skipTest("legacy model")
        scan = scanner.scan("https://abc.example.invalid/abc")
        self.assertIsNone(scan["values"][21]["value"])
        self.assertIsInstance(json.dumps(scan, allow_nan=False), str)
        home = scanner.scan("example.org")
        page = scanner.scan("docs.example.org/path")
        self.assertEqual(home["values"][21]["value"], page["values"][23 if scanner.scoped else 21]["value"])
        self.assertGreater(home["values"][21]["value"], 0)

    @unittest.skipUnless(LOG.exists(), "run the popularity study")
    def test_paired_controls(self):
        report = json.loads(LOG.read_text(encoding="utf-8"))
        experiments = report["experiments"]
        previous = json.loads((LOG.parent / "external_study.json").read_text(encoding="utf-8"))
        for source in VAL + TEST:
            for k in ("low", "review", "high", "fp", "fn"):
                self.assertEqual(experiments["blend"][source][k], previous["experiments"]["blend"][source][k])
            for key in ("blend", "rank"):
                a = experiments[key][source]
                b = experiments[key+"_adjusted"][source]
                self.assertAlmostEqual(a["ap"], b["ap"])
                self.assertEqual(sum(sum(b[k]) for k in ("low","review","high")), b["n"])
                if source in VAL:
                    self.assertLessEqual(b["phish_low_rate"], .10)
