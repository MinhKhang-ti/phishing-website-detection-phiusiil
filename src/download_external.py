"""Fetch labeled datasets from Kaggle and Mendeley, never the sites listed in them."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

RAW = Path(__file__).resolve().parents[1] / "data/raw"
KAGGLE = "https://www.kaggle.com/api/v1/datasets/download/sid321axn/malicious-urls-dataset?datasetVersionNumber=1"
KAGGLE_HASH = "d83ce942075dd63ed4d11560cfdcd9d512caa3d680e292f22cab484e8f074d01"
SOURCES = {
    "legitphish": ("hx4m73v2sf", "0ed51e4d-d160-4047-b650-3f0801eea4aa",
                  "8685e7901c3b4e73eb43c106cb166cc932dd14f76960a032c713c2c32f09dbcd"),
    "webpage": ("c2gw7fy2j4", "575316f4-ee1d-453e-a04f-7b950915b61b",
                "21093e2902e5441c86a6daf95e86e7c332046e477fdf109a579d7bd81e586d6c"),
}


def fetch():
    RAW.mkdir(exist_ok=True, parents=True)
    path = RAW / "malicious_phish.csv"
    if not path.exists() or sha256(path.read_bytes()).hexdigest() != KAGGLE_HASH:
        with urlopen(KAGGLE, timeout=90) as response:
            with ZipFile(BytesIO(response.read(30_000_000))) as archive:
                with archive.open(path.name) as member:
                    data = member.read(50_000_000)
        if sha256(data).hexdigest() != KAGGLE_HASH:
            raise ValueError("Unexpected Kaggle file hash")
        path.write_bytes(data)
        print(path.name, len(data), KAGGLE_HASH, flush=True)
    for name, (dataset, file_id, expected) in SOURCES.items():
        path = RAW / f"{name}.csv"
        if path.exists() and sha256(path.read_bytes()).hexdigest() == expected:
            continue
        url = f"https://data.mendeley.com/public-files/datasets/{dataset}/files/{file_id}/file_downloaded"
        with urlopen(Request(url, headers={"User-Agent": "PhishLens-academic-study/1.0"}), timeout=90) as response:
            data = response.read(16_000_000)
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected file hash for {name}")
        path.write_bytes(data)
        print(name, len(data), expected, flush=True)


if __name__ == "__main__":
    fetch()
