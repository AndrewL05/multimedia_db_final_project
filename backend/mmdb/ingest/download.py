"""Download and unzip the Visual Genome JSON files we need."""
from __future__ import annotations

import argparse
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://homes.cs.washington.edu/~ranjay/visualgenome/data/dataset/"
FILES = ("image_data.json", "objects.json", "relationships.json")


def download(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        if (out / name).exists():
            print("have", name)
            continue
        archive = out / (name + ".zip")
        print("fetching", name)
        urllib.request.urlretrieve(BASE + name + ".zip", archive)
        with zipfile.ZipFile(archive) as z:
            z.extract(name, out)
        archive.unlink()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    download(Path(ap.parse_args().out))
