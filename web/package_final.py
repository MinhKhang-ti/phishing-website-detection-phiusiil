"""Assemble a self-contained coursework folder from explicitly allowed outputs."""
from hashlib import sha256
from pathlib import Path
import json
from zipfile import ZIP_DEFLATED, ZipFile

from package_demo import ROOT, FILES, LICENSES

INCLUDE = (
    "README.md", "requirements.txt", "data/processed/phiusiil.sqlite",
    "reports/PhishLens.pptx", "reports/PhishLens.pdf", "reports/release_review.md",
    "reports/final_report.md", "web/package.json", "web/package-lock.json",
    "web/style.css", "web/app.js", "web/public/index.html",
)
PATTERNS = ("src/*.py","tests/test_*.py","sql/*.sql","notebooks/*.ipynb",
            "reports/*.md","reports/figures/*.png","reports/slide_assets/*.png","reports/logs/*.json","reports/popular_domains*.csv",
            "web/*.mjs","web/*.py")


def main():
    paths = {k:ROOT/k for k in (*FILES,*INCLUDE)}
    for pattern in PATTERNS:
        for p in ROOT.glob(pattern):
            paths[p.relative_to(ROOT).as_posix()] = p
    for license_name in LICENSES:
        paths["licenses/"+license_name] = ROOT/"web/node_modules"/license_name
    if any(k.startswith(("data/demo/","data/raw/",".venv/")) for k in paths):
        raise RuntimeError("Private or raw data in submission")
    paths.pop("reports/slide_assets/chart_pipeline_flow.png", None)
    out = ROOT / "PhishLens-final.zip"
    files = {}
    with ZipFile(out.with_suffix(".building"),"w",compression=ZIP_DEFLATED) as z:
        for name,src in sorted(paths.items()):
            data = src.read_bytes()
            z.writestr("PhishLens/"+name,data)
            files[name] = sha256(data).hexdigest()
        z.writestr("PhishLens/SHA256.json",json.dumps(files,indent=2)+"\n")
    with ZipFile(out.with_suffix(".building")) as z:
        for name,digest in files.items():
            if sha256(z.read("PhishLens/"+name)).hexdigest()!=digest:
                raise ValueError("Invalid entry "+name)
    out.with_suffix(".building").replace(out)
    print(out, len(files), out.stat().st_size, sha256(out.read_bytes()).hexdigest())


if __name__=="__main__":
    main()
