"""
Download the dataset into data/raw/.  (Day 1, member task M3.)

    python ml/src/fetch_data.py

Downloads UCI dataset 401 -- Gene Expression Cancer RNA-Seq -- unzips it,
and leaves data/raw/data.csv and data/raw/labels.csv in place.
The CSVs are gitignored: everyone runs this once on their own machine.

Licence: CC BY 4.0. Quote the wording verbatim in docs/data_card.md.
"""

import hashlib
import io
import shutil
import urllib.request
import tarfile
import zipfile

from common import DATA_RAW, die, rel

URL = "https://archive.ics.uci.edu/static/public/401/gene+expression+cancer+rna+seq.zip"


def main() -> None:
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    if (DATA_RAW / "data.csv").exists() and (DATA_RAW / "labels.csv").exists():
        print(f"Already present in {rel(DATA_RAW)} -- nothing to do.")
        return

    print(f"Downloading {URL}")
    print("(about 20 MB compressed, this can take a minute)")
    try:
        with urllib.request.urlopen(URL, timeout=300) as resp:
            blob = resp.read()
    except Exception as exc:  # network, DNS, TLS -- all read the same to a member
        die(f"download failed: {exc}\n       Download the zip by hand from {URL}")

    print(f"Downloaded {len(blob):,} bytes  sha256={hashlib.sha256(blob).hexdigest()[:16]}...")

    # The zip holds a single tar.gz, and the two CSVs live inside that.
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        inner_name = next((n for n in zf.namelist() if n.endswith(".tar.gz")), None)
        if inner_name is None:
            die("archive layout changed: expected a .tar.gz inside the zip")
        inner = zf.read(inner_name)

    wanted = {"data.csv", "labels.csv"}
    with tarfile.open(fileobj=io.BytesIO(inner), mode="r:gz") as tf:
        for member in tf.getmembers():
            name = member.name.rsplit("/", 1)[-1]
            if name in wanted and member.isfile():
                src = tf.extractfile(member)
                with open(DATA_RAW / name, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                print(f"extracted {name}")
                wanted.discard(name)
    if wanted:
        die(f"archive did not contain {sorted(wanted)}")

    for name in ("data.csv", "labels.csv"):
        size_mb = (DATA_RAW / name).stat().st_size / 1e6
        print(f"  {rel(DATA_RAW / name)}  {size_mb:.1f} MB")

    print("\nOK: dataset in place. Next: python ml/src/ingest.py")


if __name__ == "__main__":
    main()
