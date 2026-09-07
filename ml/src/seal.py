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


def directory_hash(directory) -> "tuple[str, list[str]]":
    """SHA-256 of a byte-identical tar of `directory`, plus the file list.

    Extracted from protocol_hash() so a second, separately-sealed directory can
    reuse the identical algorithm. The arm A path is unchanged: protocol_hash()
    below calls this with COMMITMENT and must keep returning
    8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4.
    """
    if not directory.is_dir():
        die(f"{directory.name}/ directory is missing")

    files = sorted(
        p for p in directory.rglob("*")
        if p.is_file() and p.name not in {".DS_Store", ".gitkeep"}
    )
    if not files:
        die(f"{directory.name}/ contains no files to seal")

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


def protocol_hash() -> "tuple[str, list[str]]":
    """The arm A seal. commitment/ only. Never widen this."""
    return directory_hash(COMMITMENT)


def main() -> None:
    verify = "--verify" in sys.argv

    # The arms addendum is a SEPARATE directory with a SEPARATE hash, and that
    # separation is deliberate. commitment/ is a genuine pre-registration
    # sealed 2026-09-02, before any model was fitted.
    # commitment_addendum/ is a post-hoc record written 2026-09-06, after arms
    # B and C had results. Hashing them together would (a) change commitment/'s
    # digest and break the one seal that actually predates its results, and
    # (b) launder a record into the credibility of a pre-registration.
    if "--addendum" in sys.argv:
        return seal_addendum(verify)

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


def seal_addendum(verify: bool) -> None:
    """Seal commitment_addendum/ -- the arms B/C protocol RECORD.

        python ml/src/seal.py --addendum
        python ml/src/seal.py --addendum --verify

    This hash proves the arms record has not been edited since it was written.
    It does NOT prove the record predates its results, because it does not:
    it was written on 2026-09-06, after arms B and C were scored. The file says
    so in its own header and docs/verdict.md repeats it.
    """
    import json
    from datetime import datetime, timezone

    addendum_dir = ROOT / "commitment_addendum"
    digest, files = directory_hash(addendum_dir)
    seal_path = RESULTS_DIR / "seal_addendum.json"

    if verify:
        if not seal_path.exists():
            die(f"{rel(seal_path)} does not exist -- run: "
                f"python ml/src/seal.py --addendum")
        with open(seal_path) as fh:
            sealed = json.load(fh)
        if sealed["hash"] != digest:
            die("ADDENDUM SEAL BROKEN. commitment_addendum/ has changed.\n"
                f"       recorded {sealed['recorded_on']}: {sealed['hash']}\n"
                f"       right now:            {digest}")
        print(f"addendum seal intact: {digest}")
        print(f"recorded on {sealed['recorded_on']} (post-hoc record, not a "
              f"pre-registration)")
        return

    if seal_path.exists():
        with open(seal_path) as fh:
            existing = json.load(fh)
        if existing["hash"] != digest:
            die("An addendum seal exists and does NOT match the current "
                "commitment_addendum/.\n"
                "       Editing a sealed record after the fact is the thing "
                "this file exists to rule out.\n"
                "       Talk to the lead before doing anything else.")
        print(f"Addendum already recorded on {existing['recorded_on']} -- "
              f"hash unchanged.")
        return

    recorded_on = datetime.now(timezone.utc).date().isoformat()
    print("Addendum files:")
    for f in files:
        print(f"  {f}")
    print(f"\nSHA-256: {digest}")

    write_json(seal_path, {
        "hash": digest,
        "recorded_on": recorded_on,
        "algorithm": "sha256_of_deterministic_tar_of_commitment_addendum_dir",
        "files": files,
        "status": "post_hoc_record",
        "predates_results": False,
        "pre_registered": False,
        "covers": ["arm B (uci_470)", "arm C (ptbxl_1.0.3)"],
        "parent_seal": "artifacts/results/seal.json",
        "note": (
            "This hash proves the arms B/C protocol record has not been edited "
            "since it was written on 2026-09-06. It does NOT prove the record "
            "predates its results -- it does not. Only commitment/protocol.yaml "
            "(sealed 2026-09-02, arm A) is a genuine pre-registration."
        ),
        "url": "",
    })
    print(f"\nOK: wrote {rel(seal_path)}")
    print("This is a RECORD, not a pre-registration. Do not present it as one.")


if __name__ == "__main__":
    main()
