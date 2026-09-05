"""Arm C / M1 — turn PTB-XL waveforms into a tabular feature matrix.

Reads the 100 Hz WFDB records under data/raw/ptbxl/records100/ and writes a
plain feature table that any tabular model can consume.

Run from the repository root, takes no arguments:

    python3 ml/src/ptbxl_features.py

Writes to artifacts/clean/ptbxl/:

    features.csv        21799 rows x 120 feature columns, indexed by ecg_id
    groups.csv          one column, patient_id -- THE GROUP KEY (see below)
    labels.csv          diagnostic superclasses + a binary NORM-vs-rest target
    strat_fold.csv      the dataset authors' official folds, passed through
    feature_summary.json  shapes and provenance, safe to commit

WHY groups.csv EXISTS
---------------------
21,799 recordings come from only 18,869 patients; 2,111 patients appear more
than once and one contributes 10 recordings. A random row-wise split therefore
puts the same person in train and test, which is leakage and makes every
reported number meaningless. groups.csv carries `patient_id` -- NOT ecg_id, not
a row index -- so that any downstream split can be grouped correctly.

This script deliberately does NOT create a train/test split. Per rule 1 in
CLAUDE.md, splits come from a fold manifest, never from a feature script. The
dataset authors' `strat_fold` column is passed through unchanged as provenance
so the lead can decide how Arm C's manifest is built.

No biomedical libraries and no deep learning: WFDB headers are parsed directly
and the spectra come from numpy's FFT.
"""

import ast
import json
import os
import struct

import numpy as np
import pandas as pd

# The download directory. PhysioNet's own name for the dataset is "ptb-xl",
# but the S3 prefix and some mirrors drop the hyphen, so teammates end up with
# one or the other. Accept both rather than making everyone rename a 600 MB
# directory.
# Paths resolve from the repository root, not the working directory, so this
# script runs correctly from anywhere -- the same rule common.py follows.
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _find_raw():
    for candidate in ("data/raw/ptb-xl", "data/raw/ptbxl"):
        full = os.path.join(ROOT, candidate)
        if os.path.isdir(full):
            return full
    return os.path.join(ROOT, "data/raw/ptb-xl")


RAW = _find_raw()
DB = os.path.join(RAW, "ptbxl_database.csv")
SCP = os.path.join(RAW, "scp_statements.csv")
OUT = os.path.join(ROOT, "artifacts/clean/ptbxl")

FS = 100  # sampling rate of records100, in Hz

# Frequency bands, in Hz. Chosen to sit under the 50 Hz Nyquist limit of the
# 100 Hz recordings: baseline wander, the QRS complex, and higher-frequency
# content respectively.
BANDS = [("bp_lo", 0.5, 4.0), ("bp_mid", 4.0, 15.0), ("bp_hi", 15.0, 40.0)]

TIME_FEATURES = ["mean", "std", "min", "max", "ptp", "rms"]
FREQ_FEATURES = ["dom_freq"] + [b[0] for b in BANDS]

PROGRESS_EVERY = 2000


def read_header(hea_path):
    """Parse a WFDB .hea header.

    Returns (n_sig, fs, n_samples, lead_names, gains, baselines).

    Line 1 is `record n_sig fs n_samples`. Each following line describes one
    signal: `file fmt gain(baseline)/units adc_res adc_zero init checksum bs name`.
    """
    with open(hea_path) as fh:
        lines = [ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")]

    head = lines[0].split()
    n_sig, fs, n_samples = int(head[1]), float(head[2]), int(head[3])

    lead_names, gains, baselines = [], [], []
    for ln in lines[1:1 + n_sig]:
        parts = ln.split()
        gain_field = parts[2]

        # gain may be written as "1000.0(0)/mV" -- the parenthesised value is
        # the baseline, and it overrides adc_zero when present.
        baseline = None
        if "(" in gain_field:
            gain_str, rest = gain_field.split("(", 1)
            baseline = float(rest.split(")")[0])
        else:
            gain_str = gain_field
        gain = float(gain_str.split("/")[0])
        if gain == 0:
            gain = 200.0  # WFDB convention: 0 means "unspecified", default 200
        if baseline is None:
            baseline = float(parts[4])  # adc_zero

        gains.append(gain)
        baselines.append(baseline)
        lead_names.append(parts[-1])

    return n_sig, fs, n_samples, lead_names, np.array(gains), np.array(baselines)


def read_signal(dat_path, n_sig, n_samples, gains, baselines):
    """Read a format-16 WFDB .dat file into a (n_samples, n_sig) array in mV.

    Format 16 is little-endian signed 16-bit, with the channels interleaved
    sample by sample.
    """
    raw = np.fromfile(dat_path, dtype="<i2")
    expected = n_sig * n_samples
    if raw.size < expected:
        raise ValueError(f"{dat_path}: got {raw.size} samples, expected {expected}")
    raw = raw[:expected].reshape(n_samples, n_sig)
    return (raw.astype(np.float64) - baselines) / gains


def extract_features(sig):
    """Per-lead time and frequency features for one (n_samples, n_sig) record.

    Returns a flat 1-D array ordered lead-major: all features of lead 0, then
    all features of lead 1, and so on.
    """
    n_samples = sig.shape[0]

    # --- time domain ---
    mean = sig.mean(axis=0)
    std = sig.std(axis=0)
    mn = sig.min(axis=0)
    mx = sig.max(axis=0)
    ptp = mx - mn
    rms = np.sqrt((sig ** 2).mean(axis=0))

    # --- frequency domain ---
    # Remove the DC offset first, otherwise bin 0 dominates every spectrum and
    # the dominant-frequency feature is always 0 Hz.
    centred = sig - mean
    spectrum = np.abs(np.fft.rfft(centred, axis=0)) ** 2
    freqs = np.fft.rfftfreq(n_samples, d=1.0 / FS)

    total = spectrum.sum(axis=0)
    # Guard against a flat/dead lead, which would otherwise divide by zero.
    safe_total = np.where(total > 0, total, 1.0)

    dom_freq = freqs[np.argmax(spectrum, axis=0)]

    band_powers = []
    for _, lo, hi in BANDS:
        mask = (freqs >= lo) & (freqs < hi)
        band_powers.append(spectrum[mask].sum(axis=0) / safe_total)

    per_lead = np.vstack([mean, std, mn, mx, ptp, rms, dom_freq] + band_powers)
    # per_lead is (n_features, n_sig); transpose so ordering is lead-major.
    return per_lead.T.ravel()


def build_labels(df):
    """Map PTB-XL's SCP codes onto the 5 diagnostic superclasses."""
    scp = pd.read_csv(SCP, index_col=0)
    diagnostic = scp[scp["diagnostic"] == 1]["diagnostic_class"].to_dict()

    def superclasses(scp_codes):
        codes = ast.literal_eval(scp_codes)
        found = {diagnostic[c] for c in codes if c in diagnostic}
        return sorted(found)

    supers = df["scp_codes"].apply(superclasses)

    labels = pd.DataFrame(index=df.index)
    labels["superclasses"] = supers.apply(lambda s: "|".join(s) if s else "")
    for cls in ["NORM", "MI", "STTC", "CD", "HYP"]:
        labels[cls] = supers.apply(lambda s, c=cls: int(c in s))
    # Binary target: a strictly normal ECG versus everything else.
    labels["label_norm_vs_rest"] = supers.apply(lambda s: int(s == ["NORM"]))
    return labels


def main():
    for path in (DB, SCP):
        if not os.path.exists(path):
            raise SystemExit(f"MISSING: {path}\nRun the PTB-XL download first (see docs/data_card_ptbxl.md).")

    records_dir = os.path.join(RAW, "records100")
    if not os.path.isdir(records_dir):
        raise SystemExit(f"MISSING: {records_dir}\nThe 100 Hz waveforms are not downloaded.")

    os.makedirs(OUT, exist_ok=True)

    df = pd.read_csv(DB, index_col="ecg_id")
    print(f"Metadata: {len(df)} records, {df['patient_id'].nunique()} unique patients")

    # Establish the column layout from the first record, then assume every
    # record matches it. Any record that does not is a hard error, not a
    # silently-skipped row.
    first_rel = df["filename_lr"].iloc[0]
    n_sig, fs, n_samples, lead_names, _, _ = read_header(os.path.join(RAW, first_rel) + ".hea")
    if int(fs) != FS:
        raise SystemExit(f"Expected {FS} Hz records, header says {fs} Hz")
    print(f"Signal layout: {n_sig} leads {lead_names}, {n_samples} samples @ {int(fs)} Hz")

    columns = [f"{lead}_{feat}"
               for lead in lead_names
               for feat in TIME_FEATURES + FREQ_FEATURES]
    print(f"Building {len(columns)} features ({len(TIME_FEATURES + FREQ_FEATURES)} per lead x {n_sig} leads)")
    print()

    matrix = np.empty((len(df), len(columns)), dtype=np.float32)

    for i, rel in enumerate(df["filename_lr"].to_numpy()):
        base = os.path.join(RAW, rel)
        ns, _, nsamp, _, gains, baselines = read_header(base + ".hea")
        sig = read_signal(base + ".dat", ns, nsamp, gains, baselines)
        if sig.shape != (n_samples, n_sig):
            raise SystemExit(f"{rel}: shape {sig.shape}, expected {(n_samples, n_sig)}")
        matrix[i] = extract_features(sig)

        if (i + 1) % PROGRESS_EVERY == 0:
            print(f"  {i + 1:>6} / {len(df)} records")

    print(f"  {len(df):>6} / {len(df)} records")
    print()

    features = pd.DataFrame(matrix, index=df.index, columns=columns)

    n_nan = int(np.isnan(matrix).sum())
    n_inf = int(np.isinf(matrix).sum())
    if n_nan or n_inf:
        print(f"WARNING: {n_nan} NaN and {n_inf} infinite values in the matrix")

    # The group key. One row per feature row, aligned by position, holding the
    # patient -- not the recording -- so grouped splitting is possible.
    groups = pd.DataFrame({"patient_id": df["patient_id"].astype(int).to_numpy()})

    labels = build_labels(df)
    folds = pd.DataFrame({"strat_fold": df["strat_fold"].astype(int).to_numpy()})

    features.to_csv(os.path.join(OUT, "features.csv"))
    groups.to_csv(os.path.join(OUT, "groups.csv"), index=False)
    labels.to_csv(os.path.join(OUT, "labels.csv"))
    folds.to_csv(os.path.join(OUT, "strat_fold.csv"), index=False)

    summary = {
        "dataset_id": "ptbxl_1.0.3",
        "arm": "C",
        "source_records": "records100 (100 Hz)",
        "n_rows": int(len(features)),
        "n_features": int(features.shape[1]),
        "n_leads": int(n_sig),
        "leads": list(lead_names),
        "features_per_lead": TIME_FEATURES + FREQ_FEATURES,
        "bands_hz": {name: [lo, hi] for name, lo, hi in BANDS},
        "sampling_rate_hz": FS,
        "samples_per_record": int(n_samples),
        "n_unique_patients": int(groups["patient_id"].nunique()),
        "group_key": "patient_id",
        "n_nan": n_nan,
        "n_inf": n_inf,
        "class_balance_norm_vs_rest": {
            "norm": int(labels["label_norm_vs_rest"].sum()),
            "rest": int((1 - labels["label_norm_vs_rest"]).sum()),
        },
        "splits_generated": False,
        "note": "strat_fold is the dataset authors' official patient-wise fold "
                "assignment, passed through unchanged. This script does not "
                "create splits.",
    }
    with open(os.path.join(OUT, "feature_summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2)

    print("=" * 60)
    print("Wrote to", OUT + "/")
    print(f"  features.csv        {features.shape[0]} x {features.shape[1]}")
    print(f"  groups.csv          {len(groups)} rows, header 'patient_id', {groups['patient_id'].nunique()} unique")
    print(f"  labels.csv          {labels.shape[0]} x {labels.shape[1]}")
    print(f"  strat_fold.csv      {len(folds)} rows, folds {sorted(folds['strat_fold'].unique())}")
    print("  feature_summary.json")
    print()
    print(f"NORM vs rest: {summary['class_balance_norm_vs_rest']['norm']} normal, "
          f"{summary['class_balance_norm_vs_rest']['rest']} abnormal")
    print()
    print("Verify with:  head -2 artifacts/clean/ptbxl/groups.csv")
    print("Expect the header to read 'patient_id', not an ecg_id or a row index.")
    print("=" * 60)


if __name__ == "__main__":
    main()
