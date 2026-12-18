"""Download PhiUSIIL Phishing URL Dataset (UCI ID 967) into data/raw/."""

import hashlib
import re
import urllib.request
import zipfile
from pathlib import Path

UCI_PAGE_URL = "https://archive.ics.uci.edu/dataset/967/phiusil-phishing-url-dataset"
EXPECTED_SHA256 = "0a639fd03aea6308c5b1c10c92aa23c2ce1505447a9137271865cd0badc9a59a"
STATIC_ZIP_CANDIDATES = [
    "https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip",
    "https://archive.ics.uci.edu/static/public/967/phiusil+phishing+url+dataset.zip",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def discover_zip_url() -> str:
    req = urllib.request.Request(UCI_PAGE_URL, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            html = resp.read().decode("utf-8", "replace")
        links = re.findall(r'href=["\']([^"\']*\.zip[^"\']*)["\']', html, re.I)
        for link in links:
            if link.startswith("/"):
                return f"https://archive.ics.uci.edu{link}"
            if link.startswith("http"):
                return link
    except Exception as exc:
        print(f"Page discovery fallback ({exc})")
    return STATIC_ZIP_CANDIDATES[0]


def main() -> None:
    raw_dir = Path(__file__).resolve().parents[1] / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    seen = set()
    zip_path = raw_dir / "phiusiil_uci_967.zip"

    downloaded = zip_path.is_file() and sha256_file(zip_path) == EXPECTED_SHA256
    candidates = [] if downloaded else [discover_zip_url(), *STATIC_ZIP_CANDIDATES]
    for url in candidates:
        if url in seen:
            continue
        seen.add(url)
        print(f"Trying download: {url}")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
            if hashlib.sha256(data).hexdigest() != EXPECTED_SHA256:
                print("Unexpected UCI archive checksum. Keeping the local copy.")
                continue
            zip_path.write_bytes(data)
            downloaded = True
            print(f"Downloaded {len(data):,} bytes to {zip_path}")
            break
        except Exception as exc:
            print(f"Failed ({url}): {exc}")

    if not downloaded:
        raise RuntimeError("Could not download dataset from UCI.")

    print(f"ZIP SHA256: {sha256_file(zip_path)}")
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
        print(f"Archive contents: {names}")
        name = "PhiUSIIL_Phishing_URL_Dataset.csv"
        csv_path = raw_dir / name
        data = zf.read(name)
        if not csv_path.exists():
            csv_path.write_bytes(data)
        elif sha256_file(csv_path) != hashlib.sha256(data).hexdigest():
            raise ValueError("Local CSV differs from the frozen UCI dataset. Preserving both files.")

    for item in sorted(raw_dir.iterdir()):
        if item.is_file():
            print(f"Raw file: {item.name} ({item.stat().st_size:,} bytes, sha256={sha256_file(item)[:16]}...)")


if __name__ == "__main__":
    main()
