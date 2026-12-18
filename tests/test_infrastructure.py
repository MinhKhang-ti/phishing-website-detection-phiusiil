import json
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from demo_model import Scanner, PREVIEW, ARTIFACT, decide, host_features, extended_features
from infrastructure_study import LOG, TEST, VALID
from infrastructure_models import fresh, training, MODEL
from prepare_infrastructure import OUT, old_groups
from popularity import RECENT, RECENT_DB, ranks


@unittest.skipUnless(LOG.exists(), "run src/infrastructure_study.py")
class Controls(unittest.TestCase):
    def test_consistent_totals(self):
        report = json.loads(LOG.read_text(encoding="utf-8"))
        previous = json.loads((LOG.parent/"popularity_study.json").read_text(encoding="utf-8"))
        deployed = previous["experiments"][previous["selected_on_validation"]]
        for k in TEST[:-1]:
            self.assertAlmostEqual(report["experiments"]["deployed"][k]["f1"], deployed[k]["f1"])
        for experiment in report["experiments"].values():
            for key in TEST+VALID:
                m = experiment[key]
                self.assertEqual(m["n"],sum(sum(m[g]) for g in ("high","low","review")))
                self.assertAlmostEqual(m["f1"],2*m["tp"]/(2*m["tp"]+m["fp"]+m["fn"]))
            self.assertEqual(experiment["new_test"]["n"],report["sources"]["test"]["rows"])
            self.assertEqual(experiment["new_test"]["age_and_resolves"]["n"],report["matched"]["sizes"]["test"])
        self.assertEqual(report["ssl_control"]["rows"],11055)

    @unittest.skipUnless((OUT/"train.csv").exists(), "prepare infrastructure data")
    def test_new_host_groups_disjoint(self):
        assigned = old_groups()
        for key in ("train","val","test"):
            df = fresh(key)
            self.assertTrue(df.host.is_unique)
            self.assertTrue(assigned.isdisjoint(df.group))
            assigned.update(df.group)
            self.assertTrue((df.domain_age_days.dropna()>0).all())

    @unittest.skipUnless(PREVIEW.exists() and RECENT_DB.exists() and ARTIFACT.exists(), "export preview")
    def test_preview_matches_experiment_and_keeps_primary(self):
        scanner = Scanner()
        for h in ("example.org","example.invalid"):
            first = scanner.scan(h)
            second = scanner.scan("https://www."+h+"/private?x=1")
            self.assertEqual(first["preview"],second["preview"])
            self.assertEqual(first["verdict"],decide(first["scores"]["host"],first["bounds"]))
            json.dumps(second, allow_nan=False)
            r = ranks([h],RECENT_DB,RECENT)[0]
            self.assertEqual(first["preview"]["rank"], int(r) if np.isfinite(r) else None)
            if MODEL.exists():
                import joblib
                from threadpoolctl import threadpool_limits
                model = joblib.load(MODEL)
                x = host_features(h)+extended_features(h,model["vocabulary"])+(r,)
                with threadpool_limits(limits=2):
                    a = model["trees"]["combined_2026"].predict_proba([x])[0,1]
                    b = model["text_model"].predict_proba([h])[0,1]
                self.assertAlmostEqual(first["preview"]["score"],(a+b)/2)
