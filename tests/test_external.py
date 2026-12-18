import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from external_study import LOG, OUT, pool


@unittest.skipUnless(LOG.exists(), "run src/external_study.py first")
class ExternalStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(LOG.read_text(encoding="utf-8"))

    def test_selection_and_counts(self):
        experiments = self.report["experiments"]
        winner = max(experiments, key=lambda k: experiments[k]["mean_ap"])
        self.assertEqual(winner, self.report["selected_on_validation"])
        for result in experiments.values():
            self.assertLess(result["bounds"]["low"], result["bounds"]["high"])
            for source in ("uci_val", "val", "uci_test", "test", "webpage"):
                m = result[source]
                self.assertEqual(m["n"], m["tp"] + m["fp"] + m["fn"] + m["tn"])
                for label, count in enumerate([m["tn"]+m["fp"], m["tp"]+m["fn"]]):
                    self.assertEqual(sum(m[k][label] for k in ("high","review","low")), count)

    @unittest.skipUnless((OUT / "audit.json").exists(), "prepare external data first")
    def test_no_group_leakage(self):
        seen = set()
        for name in ("uci_train", "uci_val", "uci_test", "train", "val", "test", "webpage"):
            df = pool(name)
            if name == "uci_val":
                overlap = df.group.isin(seen)
                self.assertEqual(int(overlap.sum()), self.report["sources"]["uci_val_overlap_removed"])
                df = df.loc[~overlap]
            if not name.startswith("uci_"):
                self.assertTrue(df.host.is_unique)
                self.assertEqual(len(df), self.report["sources"][name+"_split"]["rows"])
            self.assertTrue(seen.isdisjoint(df.group), name)
            seen.update(df.group)
