"""Build the local presentation archive, excluding all submitted URLs and history."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "PhishLens.cmd", "requirements-demo.txt", "DEMO.md", "models/demo.joblib",
    "src/phase3_cleaning_split.py", "src/demo_server.py", "src/demo_model.py",
    "src/subdomains.py", "src/psl/public_suffix_list.dat", "src/psl/public_suffix.md",
    "src/scope_features.py", "models/scoped.joblib","reports/logs/scope_study.json","reports/scope_study.md",
    "reports/logs/scope_audit.json", "reports/popular_domains_scoped.csv",
    "src/popularity.py", "data/processed/tranco_JLPY.sqlite",
    "models/preview_2026.joblib", "data/processed/tranco_N4J7W.sqlite",
    "reports/infrastructure_study.md", "reports/logs/infrastructure_study.json",
    "reports/popularity_study.md", "reports/logs/popularity_study.json",
    "web/public/index.html", "web/public/icon.svg", "web/public/shield.svg",
    "web/public/app.css", "web/public/app.js", "web/public/fonts/LICENSE",
    "web/public/fonts/inter-latin-wght-normal.woff2", "web/public/fonts/inter-vietnamese-wght-normal.woff2",
    "reports/logs/demo_metrics.json", "reports/logs/external_study.json", "reports/external_study.md",
)
LICENSES = ("lucide/LICENSE", "tailwindcss/LICENSE", "tailwind-merge/LICENSE.md", "clsx/license")

if __name__ == "__main__":
    output = ROOT / "PhishLens-demo.zip"
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as package:
        for name in FILES:
            package.write(ROOT / name, "PhishLens/" + name)
        for name in LICENSES:
            package.write(ROOT / "web/node_modules" / name, "PhishLens/licenses/" + name)
    with ZipFile(output) as package:
        assert package.testzip() is None
    print(output, output.stat().st_size)
