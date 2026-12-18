import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from demo_model import ARTIFACT, Scanner, features, parse_input, decide
from demo_server import History, SAMPLES


class Inputs(unittest.TestCase):
    def test_global_thresholds(self):
        bounds = dict(low=.2, high=.4)
        self.assertEqual([decide(p, bounds) for p in (.19, .2, .39, .4)],
                         ["low", "review", "review", "high"])

    def test_normalization(self):
        for url in ("https://WWW.EXAMPLE.com/", "example.com", "http://example.com/#section"):
            self.assertEqual(parse_input(url)[1], "example.com")
        self.assertEqual(len(features("example.com")), 17)
        self.assertEqual(features("example.com/docs")[:14], features("example.com")[:14])
        self.assertNotEqual(features("example.com/docs"), features("example.com"))

    def test_rejects_invalid_or_credential_urls(self):
        for url in ("", "bad input", "ftp://example.com", "javascript:alert(1)", "name",
                    "https://id:pass@example.org", "example.com:65600", "https://[", "a"*4097):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_input(url)


@unittest.skipUnless(ARTIFACT.exists(), "run src/demo_model.py to build the presentation models")
class Demo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scanner = Scanner()

    def test_examples(self):
        for example in SAMPLES:
            result = self.scanner.scan(example)
            self.assertEqual(result["verdict"], decide(result["scores"]["host"], self.scanner.report["bounds"]))
            self.assertEqual(len(set(c["id"] for c in result["cases"])), 5)
            scores = [c["similarity"] for c in result["cases"]]
            self.assertEqual(scores, sorted(scores, reverse=True))
            n = self.scanner.report["models"]["host"]["features"]
            self.assertEqual(len(result["values"]), n if self.scanner.scoped else n+3)

    def test_decision_is_path_invariant(self):
        for base in ("https://www.example.com", "http://a-b12.example.org", "https://www.uci.edu",
                     "https://192.0.2.1:8080", "https://xn--bcher-kva.example"):
            home = self.scanner.scan(base)
            for suffix in ("/news", "/a/b", "/abc?q=123", "/%31", "/item-93", "/?x=1", "#section"):
                with self.subTest(base=base, suffix=suffix):
                    page = self.scanner.scan(base+suffix)
                    self.assertEqual(page["verdict"], home["verdict"])
                    self.assertEqual(page["scores"]["host"], home["scores"]["host"])
                    self.assertEqual(page["cases"], home["cases"])

    def test_private_history(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "results.sqlite"
            history = History(path)
            scan = self.scanner.scan("https://example.com/privatepath?name=secretvalue#frag")
            stored = history.save(scan)
            self.assertEqual(history.fetch(stored["id"]), stored)
            self.assertNotIn("secretvalue", json.dumps(stored))
            self.assertNotIn(b"privatepath", path.read_bytes())
            self.assertEqual(history.rows()[0]["host"], "example.com")
            self.assertEqual(history.rows()[0]["policy"], self.scanner.report["demo"]["policy"])
            self.assertEqual(history.rows()[0]["score"], scan["scores"]["host"])
            history.clear()
            self.assertEqual(history.rows(), [])

    def test_replay_total(self):
        info = self.scanner.report
        info = info.get("legacy",info)
        counts = info["demo"]["counts"]
        self.assertEqual(sum(map(sum, counts.values())), info["demo"]["accepted"])
        self.assertEqual(info["demo"]["accepted"] + info["demo"]["rejected"], info["sizes"]["test"])
