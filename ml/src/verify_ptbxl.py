"""Completeness check for PTB-XL v1.0.3 (Arm C).

Does NOT build features. Does NOT train anything. Checks and reports only.

Run from the repository root:

    python3 ml/src/verify_ptbxl.py

Reports the numbers actually observed. It never adjusts an observed value to
match an expectation -- a mismatch is reported as a mismatch, because an
incomplete download that looks complete is the worst possible outcome here.
"""

import os

import pandas as pd

ROOT = "data/raw/ptbxl"
DB = os.path.join(ROOT, "ptbxl_database.csv")

# Published figures for PTB-XL v1.0.3, from the PhysioNet dataset page.
EXPECTED_RECORDS = 21799
EXPECTED_PATIENTS = 18869
EXPECTED_FOLDS = list(range(1, 11))

# records500 (500 Hz waveforms) was deliberately excluded from the download to
# save ~2.4 GB of disk. records100 (100 Hz) is sufficient for the planned
# tabular ingestion adapter. Absence of records500 is expected, not a failure.
WAVEFORM_DIRS = ["records100", "records500"]
OPTIONAL_WAVEFORM_DIRS = {"records500"}


def main():
    if not os.path.exists(DB):
        print("MISSING:", DB)
        print("Download ptbxl_database.csv into data/raw/ptbxl/ first.")
        return

    df = pd.read_csv(DB, index_col="ecg_id")

    n_records = len(df)
    n_patients = df["patient_id"].nunique()
    folds = sorted(int(f) for f in df["strat_fold"].unique())
    missing = int(df.isna().sum().sum())

    print("=" * 55)
    print("PTB-XL v1.0.3 - verification")
    print("=" * 55)
    print(f"Records (rows)      : {n_records} (expected {EXPECTED_RECORDS})")
    print(f"Columns             : {df.shape[1]} (+1 index column ecg_id)")
    print(f"Unique patients     : {n_patients} (expected {EXPECTED_PATIENTS})")
    print(f"strat_fold values   : {folds}")
    print(f"Number of folds     : {len(folds)} (expected 10)")
    print(f"Blank cells in file : {missing}")
    print()

    print("Recordings per fold:")
    print(df["strat_fold"].value_counts().sort_index().to_string())
    print()

    # The critical property: more recordings than patients means patients repeat.
    multi = df["patient_id"].value_counts()
    print(f"Patients with more than one ECG : {int((multi > 1).sum())}")
    print(f"Most ECGs for a single patient  : {int(multi.max())}")
    print()

    waveforms_ok = True
    for folder in WAVEFORM_DIRS:
        path = os.path.join(ROOT, folder)
        if os.path.isdir(path):
            n_dat = sum(f.endswith(".dat") for _, _, fs in os.walk(path) for f in fs)
            n_hea = sum(f.endswith(".hea") for _, _, fs in os.walk(path) for f in fs)
            print(f"{folder}: {n_dat} .dat files, {n_hea} .hea files")
            if n_dat != EXPECTED_RECORDS or n_hea != EXPECTED_RECORDS:
                waveforms_ok = False
        elif folder in OPTIONAL_WAVEFORM_DIRS:
            print(f"{folder}: NOT DOWNLOADED (deliberately excluded, see data card)")
        else:
            print(f"{folder}: NOT PRESENT (waveforms not downloaded yet)")
            waveforms_ok = False
    print()

    metadata_ok = (
        n_records == EXPECTED_RECORDS
        and n_patients == EXPECTED_PATIENTS
        and folds == EXPECTED_FOLDS
    )

    print("Metadata :", "PASS" if metadata_ok else "MISMATCH - report the actual numbers to the lead")
    print("Waveforms:", "PASS" if waveforms_ok else "MISMATCH - report the actual counts to the lead")
    print("RESULT   :", "PASS" if (metadata_ok and waveforms_ok) else "MISMATCH")
    print("=" * 55)


if __name__ == "__main__":
    main()
