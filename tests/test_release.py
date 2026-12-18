"""Independently replay both holdouts from the data used for the final report."""
import json
import sqlite3
import sys
import unittest
from contextlib import closing
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from demo_model import Scanner, ARTIFACT
from scope_features import SCOPED, PATH_LABELS, domain_matrix
from popularity import DB, RECENT_DB, RECENT, ranks
from train_scopes import OUT, LOG, load_scope, metrics
from subdomains import score_home, parts


class ReleaseChecks(unittest.TestCase):
    @unittest.skipUnless(SCOPED.exists() and ARTIFACT.exists() and (OUT/"new_path.csv").exists(),
                         "Rebuild the final demo and splits using DEMO.md")
    @threadpool_limits.wrap(limits=3)
    def test_rescore_both_holdouts(self):
        scanner = Scanner()
        report = json.loads(LOG.read_text(encoding="utf-8"))
        self.assertEqual(scanner.report["scopes"], report)
        self.assertEqual(scanner.report["demo"]["policy"], "homepage_path_v2_1")
        for kind in ("home", "path"):
            frame = load_scope(kind)
            df = frame.loc[frame.split.eq("test")]
            if kind=="home":
                matrix = domain_matrix(df.host,scanner.scoped["vocabulary"],ranks(df.group),
                                       ranks(df.group,RECENT_DB,RECENT))
                p, features, detail = score_home(scanner.scoped,df.host,matrix)
                old = scanner.scoped["home"].predict_proba(matrix)[:,1]
                sub = np.array([bool(parts(h)[0]) for h in df.host])
                self.assertEqual(len(detail),int(sub.sum()))
                np.testing.assert_array_equal(old[~sub],p[~sub])
                ranked = np.isfinite(features[:,23:25]).any(axis=1)
                cfg = report["home"]
                no_trial,_,_ = score_home(scanner.scoped,df.host,matrix,trial_weights=())
                np.testing.assert_array_equal(p,no_trial)
                stable = [i for i,row in detail.items() if not row["private"] and
                          (features[i,23:25]<=10000).all()]
                self.assertEqual(stable,[i for i,r in detail.items() if "split" in r])
                for label in ("v2.1",str(1/3),"0.3"):
                    values = p[stable] if label=="v2.1" else np.array([detail[i]["split"]["scores"][label] for i in stable])
                    self.assertEqual(metrics(df.target.to_numpy()[stable],values,cfg["threshold"],cfg["bounds"]),
                                     cfg["subdomains"]["test"]["split_tfidf"][label])
                v2 = np.array([(2*detail[i]["structure"]+detail[i]["characters"])/3
                               if i in detail else old[i] for i in range(len(p))])
                changed = p != v2
                self.assertEqual(int(changed.sum()),cfg["subdomains"]["test"]["all"]["adjusted"])
                self.assertTrue((p[changed] < v2[changed]).all())
                self.assertTrue((v2[changed] < cfg["bounds"]["high"]).all())
                self.assertTrue((v2[changed] >= cfg["bounds"]["low"]).all())
                self.assertTrue((features[changed,23:25]<=10000).all())
                for subset, selection in (("all",sub),("ranked",sub & ranked),("unranked",sub & ~ranked)):
                    stats = cfg["subdomains"]["test"][subset]
                    for label, scores in (("before",old),("v2",v2),("after",p)):
                        for name,mask in (("low",scores<cfg["bounds"]["low"]),("high",scores>=cfg["bounds"]["high"])):
                            counts = np.bincount(df.target.to_numpy()[mask & selection],minlength=2)
                            self.assertEqual(counts.tolist(),stats[label][name])
                    for name, target in (("low",1),("high",0)):
                        self.assertLess(stats["after"][name][target],stats["before"][name][target])
            else:
                matrix = df[list(PATH_LABELS)].to_numpy(dtype=float)
                p = scanner.scoped[kind].predict_proba(matrix)[:,1]
            self.assertTrue(np.isfinite(p).all())
            cfg = report[kind]
            low = p < cfg["bounds"]["low"]
            high = p >= cfg["bounds"]["high"]
            self.assertFalse((low & high).any())
            y = df.target.to_numpy()
            for source, expected in cfg["test"].items():
                mask = (df.source==source).to_numpy() if source!="all" else np.ones(len(y),dtype=bool)
                if source=="all" and kind=="path":
                    mask &= (df.source!="uci").to_numpy()
                for name, condition in (("low",low),("high",high),("review",~(low|high))):
                    self.assertEqual(np.bincount(y[condition & mask],minlength=2).tolist(),expected[name])
                codes = 2*y[mask]+(p[mask]>=cfg["threshold"])
                self.assertEqual(np.bincount(codes,minlength=4).tolist(),
                                 [expected[k] for k in ("tn","fp","fn","tp")])
                self.assertAlmostEqual(expected["f1"],2*expected["tp"]/
                                       (2*expected["tp"]+expected["fp"]+expected["fn"]))

    @unittest.skipUnless(DB.exists() and RECENT_DB.exists(), "Build the ranking snapshots")
    def test_sqlite_snapshots(self):
        for db in (DB, RECENT_DB):
            with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)) as con:
                self.assertEqual(con.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                self.assertEqual(con.execute("SELECT COUNT(*), MIN(rank), MAX(rank) FROM domain_popularity").fetchone(),
                                 (1000000,1,1000000))
