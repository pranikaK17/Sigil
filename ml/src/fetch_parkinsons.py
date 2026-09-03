"""
Download and extract the Parkinson's Disease Classification dataset (Arm B).

    python ml/src/fetch_parkinsons.py

Downloads UCI dataset 470 -- Parkinson's Disease Classification -- unzips
the archive, extracts pd_speech_features.csv, and leaves it in place at:
    data/raw/parkinsons/pd_speech_features.csv

The CSV is gitignored: everyone runs this once on their own machine.
Licence: CC BY 4.0.
"""

import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

URL = "https://archive.ics.uci.edu/static/public/470/parkinson+s+disease+classification.zip"


def get_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def unpack_rar(rar_bytes: bytes, target_csv: Path) -> None:
    # Write temp rar and unpack using system tool (bsdtar or unar)
    temp_rar = target_csv.parent / "_temp_pd.rar"
    try:
        with open(temp_rar, "wb") as f:
            f.write(rar_bytes)

        # Check available unpacker
        bsdtar = shutil.which("bsdtar") or "/usr/bin/bsdtar"
        unar = shutil.which("unar")

        if os.path.exists(bsdtar):
            cmd = [bsdtar, "-xf", str(temp_rar), "-C", str(target_csv.parent)]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(f"bsdtar failed: {res.stderr}")
        elif unar:
            cmd = [unar, "-o", str(target_csv.parent), "-f", str(temp_rar)]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(f"unar failed: {res.stderr}")
        else:
            raise RuntimeError(
                "No RAR unpacker found. On macOS, bsdtar is built-in. "
                "Or install unar: brew install unar"
            )
    finally:
        if temp_rar.exists():
            temp_rar.unlink()


def main() -> None:
    root = get_repo_root()
    target_dir = root / "data" / "raw" / "parkinsons"
    target_csv = target_dir / "pd_speech_features.csv"
    target_dir.mkdir(parents=True, exist_ok=True)

    if target_csv.exists() and target_csv.stat().st_size > 1_000_000:
        print(f"Downloaded {target_csv.stat().st_size:,} bytes")
        print(f"extracted {target_csv.name}")
        print("OK: arm B raw data in place. Next: python ml/src/verify_parkinsons.py")
        return

    print(f"Downloading {URL}")
    print("(about 25 MB compressed)")
    blob = None
    try:
        req = urllib.request.Request(
            URL,
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
        )
        with urllib.request.urlopen(req, timeout=300) as resp:
            blob = resp.read()
        print(f"Downloaded {len(blob):,} bytes")
    except Exception as exc:
        # Fallback check if user already has it in Downloads
        user_home = Path.home()
        local_rar = user_home / "Downloads" / "pd_speech_features.rar"
        local_zip = user_home / "Downloads" / "parkinson+s+disease+classification.zip"

        if local_rar.exists():
            print(f"Using local cached archive from {local_rar}")
            with open(local_rar, "rb") as f:
                rar_bytes = f.read()
            unpack_rar(rar_bytes, target_csv)
            print(f"extracted {target_csv.name}")
            print("OK: arm B raw data in place. Next: python ml/src/verify_parkinsons.py")
            return
        elif local_zip.exists():
            print(f"Using local cached archive from {local_zip}")
            with open(local_zip, "rb") as f:
                blob = f.read()
        else:
            sys.exit(
                f"PROBLEM: download failed: {exc}\n"
                f"Download the zip by hand from https://archive.ics.uci.edu/dataset/470/parkinson+s+disease+classification\n"
                f"and place pd_speech_features.csv at {target_csv}"
            )

    # The UCI zip contains pd_speech_features.rar
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        rar_name = next((n for n in zf.namelist() if n.endswith(".rar")), None)
        if not rar_name:
            # Check if CSV is directly in zip
            csv_name = next((n for n in zf.namelist() if n.endswith(".csv")), None)
            if csv_name:
                with open(target_csv, "wb") as dst:
                    dst.write(zf.read(csv_name))
                print(f"extracted {target_csv.name}")
                print("OK: arm B raw data in place. Next: python ml/src/verify_parkinsons.py")
                return
            sys.exit("PROBLEM: archive layout changed: expected a .rar or .csv inside the zip")

        rar_bytes = zf.read(rar_name)

    unpack_rar(rar_bytes, target_csv)

    if not target_csv.exists():
        sys.exit(f"PROBLEM: extraction did not produce {target_csv}")

    print(f"extracted {target_csv.name}")
    print("OK: arm B raw data in place. Next: python ml/src/verify_parkinsons.py")


if __name__ == "__main__":
    main()
