import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from scope_features import path_counts, SCOPED
from demo_model import Scanner, ARTIFACT, decide
from train_scopes import load_scope, OUT
from subdomains import parts, inherit, split_matrix


class SuffixChecks(unittest.TestCase):
    def test_suffixes(self):
        self.assertEqual(parts("example.edu.vn"), ("","example.edu.vn",False))
        self.assertEqual(parts("a.b.example.edu.vn"), ("a.b","example.edu.vn",False))
        self.assertEqual(parts("user.github.io"), ("user","github.io",True))
        self.assertEqual(parts("a.b.ck"), ("","a.b.ck",False))
        self.assertEqual(parts("x.www.ck"), ("x","www.ck",False))
        for ip in ("192.0.2.1","2001:db8::1"):
            self.assertEqual(parts(ip), ("",ip,False))


@unittest.skipUnless(SCOPED.exists() and ARTIFACT.exists(),"train the two scoped classifiers")
class ScopeChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Scanner()

    def test_local_and_browser_counts(self):
        base = self.s.scan("example.org")
        for rest in ["/docs","/docs/index?arg=1","?name=value","/bài?id=123#private","/page.php?a=1&b=2"]:
            counts = list(path_counts(rest))
            direct = self.s.scan("example.org"+rest)
            via_ui = self.s.scan("example.org", counts)
            self.assertEqual(direct,via_ui)
            self.assertEqual(direct["scores"],base["scores"])
            p = direct["path"]
            self.assertEqual(p["verdict"],decide(p["score"],p["bounds"]))
            self.assertNotIn("private",json.dumps(direct))
        self.assertEqual(path_counts("/docs/index?arg=1"),(11,2,5,1,0,0,0,0,5,1,0,0,0,5,1,0,0,0))
        for rest in ["","/","#frag","/#frag"]:
            self.assertIsNone(self.s.scan("example.org"+rest)["path"])

    def test_bad_counts(self):
        for counts in [[5], "private", [1.3]*18, [99999]*18, [-1]*18, [0]*18]:
            with self.assertRaises(ValueError):
                self.s.scan("example.org",counts)
        with self.assertRaises(ValueError):
            self.s.scan("example.org/a",list(path_counts("/b")))

    def test_subdomain_components(self):
        for base in ("shop.example.org","a.example.edu.vn","test.github.io"):
            r = self.s.scan(base)
            detail = r["subdomain"]
            self.assertEqual(detail["prefix"]+"."+detail["parent"],base)
            raw = (2*detail["structure"]+detail["characters"])/3
            weight = detail.get("parent_weight",0)
            self.assertAlmostEqual(r["scores"]["host"],(1-weight)*raw+weight*detail.get("parent_score",0))
            self.assertEqual(self.s.scan(base+"/news?x=1")["subdomain"],detail)
        for h in ("example.org","www.example.org","example.edu.vn","192.0.2.1"):
            self.assertIsNone(self.s.scan(h)["subdomain"])

    def test_parent_inheritance_guards(self):
        import numpy as np
        from unittest.mock import Mock
        bundle = dict(self.s.scoped, home=Mock(), subdomain={"parent_weights":{"sample":.8}})
        bundle["home"].predict_proba.return_value = np.array([[.95,.05],[.7,.3]])
        scores = np.array([.25,.25,.25,.25,.25,.25,.9,.05,.25,.25])
        matrix = np.full((len(scores),25),5.)
        matrix[2,23] = np.nan
        matrix[3,24] = 10001
        details = {i:dict(prefix="sample",parent="example.org",private=False,
                          structure=.25,characters=.25) for i in range(len(scores))}
        details[1]["private"] = True
        details[4]["prefix"] = "a.sample"
        details[5]["prefix"] = "unknown"
        details[8]["characters"] = .8
        old = scores.copy()
        inherit(bundle,details,scores,matrix)
        self.assertAlmostEqual(scores[0],.09)
        np.testing.assert_array_equal(old[1:],scores[1:])
        self.assertEqual(details[0]["parent_weight"],.8)
        self.assertNotIn("parent_weight",details[9])

    def test_independent_character_columns(self):
        model = self.s.scoped["subdomain"]["split"]
        rows = [("docs","example.com",False),("mail","example.com",False),("docs","other.org",False)]
        x = split_matrix(model, rows)
        n = len(model["prefix"].vocabulary_)
        self.assertEqual(x.shape[1],n+len(model["parent"].vocabulary_))
        self.assertEqual((x[0,:n]!=x[2,:n]).nnz,0)
        self.assertEqual((x[0,n:]!=x[1,n:]).nnz,0)
        self.assertGreater((x[0,:n]!=x[1,:n]).nnz,0)
        self.assertGreater((x[0,n:]!=x[2,n:]).nnz,0)

    def test_split_trial_isolated(self):
        for host in ("docs.google.com","music.youtube.com"):
            result = self.s.scan(host)
            self.assertIn("0.3",result["subdomain"]["split"]["scores"])
            self.assertEqual(result["subdomain"],self.s.scan(host+"/a?x=1")["subdomain"])
        for host in ("sample.github.io","sub.example.invalid"):
            self.assertNotIn("split",self.s.scan(host)["subdomain"])

    @unittest.skipUnless((OUT/"uci_home.csv").exists(),"prepare scopes")
    def test_holdout_and_support(self):
        groups = {}
        for kind in ("home","path"):
            df = load_scope(kind)
            for k in ("train","val","test"):
                for group in df.loc[df.split.eq(k),"group"].unique():
                    self.assertEqual(groups.setdefault(group,k),k)
            if kind=="path":
                df = df[df.source!="uci"]
            else:
                self.assertTrue(df.host.is_unique)
                parents = df.host.map(lambda h: parts(h)[1])
                self.assertEqual(df.groupby(parents).split.nunique().max(),1)
            r = self.s.report["scopes"][kind]
            self.assertEqual(r["train"],int(df.split.eq("train").sum()))
            self.assertEqual(r["test"]["all"]["n"],int(df.split.eq("test").sum()))
            for m in r["test"].values():
                self.assertEqual(m["n"],sum(sum(m[v]) for v in ("high","review","low")))
