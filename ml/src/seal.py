"""
Seal the evaluation protocol and publish its hash.  (Day 1, member task M2.)

    python ml/src/seal.py           # compute the hash and write seal.json
    python ml/src/seal.py --verify  # recompute and check nothing has changed

What this does: builds a deterministic tar of commitment/ (fixed order,
fixed timestamps, so the same contents always give the same bytes) and
takes its SHA-256. The 64-character result goes in artifacts/results/seal.json.

Why it matters: publishing that hash before any experiment runs is proof
that we chose our metrics, our model list and our decision rule in advance,
rather than picking whichever comparison happened to flatter us afterwards.
Once published, commitment/ is never edited again -- editing it changes the
hash and the seal stops meaning anything.

Post the hash publicly with the date and screenshot it.
"""

import hashlib
import io
import sys
import tarfile

from common import COMMITMENT, RESULTS_DIR, ROOT, die, rel, write_json

FIXED_MTIME = 0  # any constant; it just has to not depend on the filesystem


def protocol_hash() -> "tuple[str, list[str]]":
    """SHA-256 of a byte-identical tar of commitment/, plus the file list."""
    if not COMMITMENT.is_dir():
        die("commitment/ directory is missing")

    files = sorted(
        p for p in COMMITMENT.rglob("*")
        if p.is_file() and p.name not in {".DS_Store", ".gitkeep"}
    )
    if not files:
        die("commitment/ contains no files to seal")

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tar:
        for path in files:
            info = tar.gettarinfo(str(path), arcname=str(path.relative_to(ROOT)))
            # Strip everything that varies between machines so the hash
            # depends on the CONTENT alone.
            info.mtime = FIXED_MTIME
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mode = 0o644
            with open(path, "rb") as fh:
                tar.addfile(info, fh)

    digest = hashlib.sha256(buf.getvalue()).hexdigest()
    return digest, [str(p.relative_to(ROOT)) for p in files]


def main() -> None:
    verify = "--verify" in sys.argv
    digest, files = protocol_hash()
    seal_path = RESULTS_DIR / "seal.json"

    if verify:
        if not seal_path.exists():
            die(f"{rel(seal_path)} does not exist yet -- run: python ml/src/seal.py")
        import json
        with open(seal_path) as fh:
            sealed = json.load(fh)
        if sealed["hash"] != digest:
            die(
                "SEAL BROKEN. commitment/ has changed since it was sealed.\n"
                f"       sealed on {sealed['sealed_on']}: {sealed['hash']}\n"
                f"       right now:            {digest}\n"
                "       Restore the committed version of commitment/ -- do not re-seal."
            )
        print(f"seal intact: {digest}")
        print(f"sealed on {sealed['sealed_on']}")
        return

    if seal_path.exists():
        import json
        with open(seal_path) as fh:
            existing = json.load(fh)
        if existing["hash"] != digest:
            die(
                "A seal already exists and does NOT match the current commitment/.\n"
                "       Re-sealing would destroy the whole point of the seal.\n"
                "       Talk to the lead before doing anything else."
            )
        print(f"Already sealed on {existing['sealed_on']} -- hash unchanged.")
        return

    from datetime import date, timezone, datetime

    sealed_on = datetime.now(timezone.utc).date().isoformat()
    print("Sealed files:")
    for f in files:
        print(f"  {f}")
    print(f"\nSHA-256: {digest}")
    print(f"sealed_on: {sealed_on}")

    write_json(seal_path, {
        "hash": digest,
        "sealed_on": sealed_on,
        "algorithm": "sha256_of_deterministic_tar_of_commitment_dir",
        "files": files,
        "url": "",  # fill in with the public post once it exists
    })
    print(f"\nOK: wrote {rel(seal_path)}")
    print("Now: post the hash publicly with today's date, screenshot it,")
    print("     paste the link into the 'url' field, and commit.")


if __name__ == "__main__":
    main()
