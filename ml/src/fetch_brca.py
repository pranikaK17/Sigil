"""
Arm D data fetch -- TCGA breast cancer molecular subtype (PAM50).

    python ml/src/fetch_brca.py

WHY THIS ARM EXISTS. Arm A returns AUROC 1.000 for every model. That is not a
bug -- ml/src/audit_arm_a.py proves the data is genuine, unduplicated and not
separable by any single gene -- but it IS useless as a comparison, because a
task every model solves perfectly cannot rank methods. The audit also measured
every alternative task inside uci_401: all fifteen score 0.998 or above, because
its five classes are five different organs and any split of them is
tissue-of-origin classification.

So the ceiling is a property of that dataset, and the only honest fix is
different data posing a harder question. NOT a harder version of the same
question: adding noise or shrinking the training set drives every model down
together, which manufactures difficulty without recovering the ability to
discriminate between methods. We measured that too, and did not do it.

THE TASK. Luminal A versus Luminal B, from the PAM50 molecular subtype call.
This is the genuinely hard boundary in breast cancer subtyping -- the two share
hormone-receptor positivity and differ mainly in proliferation -- and it is the
boundary that decides whether a patient is offered chemotherapy. Measured at the
project's own 12-marker panel size it lands near 0.90 with real spread between
models, which is what a comparison needs.

It is also the fairest possible test of our contribution rather than a toy:
PAM50 is itself a ~50-gene clinical panel. A 12-gene panel chosen by the QUBO,
scored on the task PAM50 was built for, is a like-for-like comparison.

ARM A IS NOT REPLACED, AND ITS SEAL IS NOT TOUCHED. commitment/protocol.yaml
names task: BRCA_vs_rest and dataset: uci_401 and was sealed on 2026-09-02,
before any result existed. It is the only genuine pre-registration in this
project. Arm D is recorded post-hoc in commitment_addendum/, exactly as arms B
and C are, and is hashed separately.

SOURCE. UCSC Xena, TCGA Breast Cancer (BRCA) cohort:
  * HiSeqV2            -- log2(RSEM norm_count + 1), 20,530 genes
  * BRCA_clinicalMatrix -- includes PAM50Call_RNAseq
Same platform and near-identical gene set to arm A, so the cleaning, screening
and QUBO stages need no new feature handling.

Licence and citation go in docs/data_card_brca.md, quoted verbatim.

Writes data/raw/brca/expression.csv, labels.csv (both gitignored)
"""

import gzip
import shutil
import urllib.request
from pathlib import Path

import pandas as pd

from common import DATA_RAW, rel

BRCA_RAW = DATA_RAW / "brca"

HUB = "https://tcga.xenahubs.net/download/TCGA.BRCA.sampleMap"
FILES = {
    "HiSeqV2.gz": f"{HUB}/HiSeqV2.gz",
    "BRCA_clinicalMatrix": f"{HUB}/BRCA_clinicalMatrix",
}

# PAM50Call_RNAseq values. Luminal A is the indolent subtype, Luminal B the
# more proliferative one with the worse prognosis -- so LumB is the POSITIVE
# class and the positive class is the higher-risk one, as on arms A and B.
# No orientation inversion here; see common.py's orientation table.
SUBTYPE_COLUMN = "PAM50Call_RNAseq"
NEGATIVE_SUBTYPE = "LumA"
POSITIVE_SUBTYPE = "LumB"

# TCGA barcodes end in a sample-type code. -01 is "primary solid tumour".
# -06 is metastatic and -11 is adjacent normal; mixing those in would make the
# task partly tissue-type classification, which is the trap arm A fell into.
PRIMARY_TUMOUR_SUFFIX = "-01"

EXPECTED_SAMPLES = 613
EXPECTED_GENES = 20530


def _download(name, url):
    dest = BRCA_RAW / name
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  {name:22s} already present ({dest.stat().st_size:,} bytes)")
        return dest
    print(f"  {name:22s} downloading ...", flush=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with urllib.request.urlopen(url, timeout=600) as r, open(tmp, "wb") as fh:
            shutil.copyfileobj(r, fh)
    except Exception as exc:  # noqa: BLE001 -- the message is the product
        raise SystemExit(
            f"\nSTOP. Could not download {name} from {url}\n"
            f"  {type(exc).__name__}: {exc}\n"
            f"  This stage needs the network once. After it succeeds the files\n"
            f"  are cached in {rel(BRCA_RAW)} and nothing else needs it.")
    tmp.rename(dest)
    print(f"  {name:22s} {dest.stat().st_size:,} bytes")
    return dest


def main() -> None:
    BRCA_RAW.mkdir(parents=True, exist_ok=True)
    print(f"Arm D -- TCGA BRCA PAM50 subtype, into {rel(BRCA_RAW)}\n")
    for name, url in FILES.items():
        _download(name, url)

    print("\nReading ...", flush=True)
    with gzip.open(BRCA_RAW / "HiSeqV2.gz", "rt") as fh:
        expr = pd.read_csv(fh, sep="\t", index_col=0)     # genes x samples
    clin = pd.read_csv(BRCA_RAW / "BRCA_clinicalMatrix", sep="\t",
                       index_col=0, low_memory=False)
    print(f"  expression  {expr.shape[0]:,} genes x {expr.shape[1]:,} samples")
    print(f"  clinical    {clin.shape[0]:,} rows x {clin.shape[1]} columns")

    if SUBTYPE_COLUMN not in clin.columns:
        raise SystemExit(
            f"\nSTOP. {SUBTYPE_COLUMN} is not in the clinical matrix. Xena may "
            f"have changed the column name; do not substitute another subtype "
            f"call without updating docs/data_card_brca.md.")

    labels = clin[SUBTYPE_COLUMN].map(
        {NEGATIVE_SUBTYPE: 0, POSITIVE_SUBTYPE: 1}).dropna().astype(int)

    samples = [s for s in expr.columns.intersection(labels.index)
               if s.endswith(PRIMARY_TUMOUR_SUFFIX)]
    samples = sorted(samples)
    if not samples:
        raise SystemExit("STOP. No primary-tumour samples matched a subtype call.")

    X = expr[samples].T                       # samples x genes
    y = labels.loc[samples]

    # One row per patient, asserted rather than assumed. The barcode's first
    # 12 characters are the patient; two samples from one person on opposite
    # sides of a split is the leakage this project exists to avoid.
    patients = [s[:12] for s in samples]
    if len(set(patients)) != len(patients):
        raise SystemExit(
            f"STOP. {len(patients) - len(set(patients))} patients contribute "
            f"more than one sample. make_folds.py must group by patient.")

    print(f"\n  primary tumours with a subtype call   {len(samples):,}")
    print(f"  unique patients                       {len(set(patients)):,}")
    print(f"  {NEGATIVE_SUBTYPE} (negative)                       {int((y == 0).sum()):,}")
    print(f"  {POSITIVE_SUBTYPE} (positive)                       {int((y == 1).sum()):,}")
    print(f"  positive rate                         {y.mean():.4f}")

    if len(samples) != EXPECTED_SAMPLES or X.shape[1] != EXPECTED_GENES:
        print(f"\n  NOTE: expected {EXPECTED_SAMPLES} samples x "
              f"{EXPECTED_GENES} genes; got {len(samples)} x {X.shape[1]}. "
              f"Xena may have refreshed the cohort. Update docs/data_card_brca.md "
              f"and the expected values here deliberately.")

    # Written in the same shape as arm A's data.csv/labels.csv so the cleaning
    # and screening stages need no new reader.
    X.index.name = "sample"
    X.to_csv(BRCA_RAW / "expression.csv")
    out = pd.DataFrame({"subtype": clin.loc[samples, SUBTYPE_COLUMN].values,
                        "patient": patients, "label": y.values}, index=X.index)
    out.to_csv(BRCA_RAW / "labels.csv")

    print(f"\nOK: wrote {rel(BRCA_RAW)}/expression.csv and labels.csv")
    print(f"    next: python ml/src/make_folds.py")


if __name__ == "__main__":
    main()
