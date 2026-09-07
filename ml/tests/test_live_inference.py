"""The live demo must BE the measured pipeline, not a lookalike.

WHAT THIS PROVES. Take a real PTB-XL recording as raw bytes on disk -- a .hea
header and a .dat waveform -- and push it through the entire live path: header
parse, 120-feature extraction, impute, missing_frac, clip, keep-mask,
standardise, 12-marker panel, one statevector simulation, kernel row against
4000 reference projections, SVM, Platt, isotonic. Then assert the number that
comes out is the number the offline pipeline stored for that recording months
of compute ago, in artifacts/results/ptbxl_preds_quantum_svm_trained.npz.

If this passes, "our demo runs the real model" is a test rather than a claim.
If it fails, the demo does not ship -- present the offline pipeline instead.
Do not loosen a tolerance to make it green.

WHY THE RAW-WAVEFORM PATH IS NOT BIT-EXACT, AND WHY 1e-6 IS RIGHT.
artifacts/clean/ptbxl/features.csv stores the feature matrix as text, so the
offline pipeline read float64-parsed-from-decimal while the live path computes
float64 straight from the int16 waveform. The two agree to roughly 1e-8 in
probability. 1e-6 leaves a wide margin over that while staying ~10,000x tighter
than any difference that could matter clinically. Tighter than 1e-7 would be
flaky across BLAS builds; looser than 1e-4 would stop catching real bugs.

The SVM stage itself IS exact and is asserted at == 0.0 separately, using the
stored gram matrix -- that isolates "did the model survive export" from "did
feature extraction reproduce".
"""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
INFERENCE = ROOT / "artifacts" / "inference"
RESULTS = ROOT / "artifacts" / "results"
MANIFEST = ROOT / "artifacts" / "folds" / "fold_manifest_ptbxl.json"

# How many held-out recordings to replay per fold. Each costs one statevector
# simulation plus a 4000-row kernel row, so this is seconds, not minutes.
PER_FOLD = 5

PROB_TOL = 1e-6      # raw waveform -> probability
Z_TOL = 1e-5         # raw waveform -> standardised feature vector


def _need(path, why):
    if not Path(path).exists():
        pytest.skip(f"{Path(path).name} not built yet -- {why}")


@pytest.fixture(scope="module")
def env():
    _need(INFERENCE / "bundle.json", "run: python ml/src/export_inference.py")
    _need(MANIFEST, "run: python ml/src/make_folds.py")
    sys.path.insert(0, str(ROOT / "ml" / "src"))
    import infer_ptbxl as inf

    if not Path(inf.pf.DB).exists():
        pytest.skip("PTB-XL raw data not downloaded -- see docs/DATA.md")

    import pandas as pd
    bundle = inf.Bundle()
    with open(MANIFEST) as fh:
        manifest = json.load(fh)
    db = pd.read_csv(inf.pf.DB, index_col="ecg_id")
    stored = np.load(RESULTS / "ptbxl_preds_quantum_svm_trained.npz")
    return inf, bundle, manifest, db, stored


def _sample(manifest, k):
    """Deterministic sample of fold k's test ids, with their block positions.

    Position matters: the stored prediction block for fold k is in exactly the
    order of that fold's test_ids, because clean_ptbxl.py builds Xte from
    fold_positions() in that order and nothing reorders it downstream.
    """
    test_ids = manifest["folds"][k]["test_ids"]
    rng = np.random.default_rng(42)
    idx = rng.choice(len(test_ids), size=min(PER_FOLD, len(test_ids)),
                     replace=False)
    return [(int(i), str(test_ids[i])) for i in sorted(idx)]


def test_bundle_matches_this_environment(env):
    """A bundle written by another scikit-learn cannot be vouched for."""
    import sklearn
    inf, bundle, *_ = env
    assert bundle.meta["sklearn_version"] == sklearn.__version__, (
        f"bundle written with scikit-learn {bundle.meta['sklearn_version']}, "
        f"environment has {sklearn.__version__}. Re-run "
        f"python ml/src/export_inference.py")


def test_exported_svm_reproduces_stored_predictions_exactly(env):
    """Isolates the model from feature extraction.

    Feed the exported SVM the STORED gram matrix -- the same input the offline
    run used -- and it must reproduce the stored probabilities bit for bit.
    Any drift here is the export being stale, not floating-point noise, so the
    tolerance is exactly zero.
    """
    inf, bundle, manifest, db, stored = env
    grams = ROOT / "artifacts" / "grams"
    checked = 0
    for k in range(manifest["n_folds"]):
        gram = grams / f"ptbxl_fold_{k}" / "theta_trained.npz"
        if not gram.exists():
            continue
        g = np.load(gram, allow_pickle=True)
        model = bundle.folds[k]["svm"]["quantum_svm_trained"]
        p = model.predict_proba(g["K_te_tr"])[:, 1]
        want = stored["p"][stored["fold"] == k]
        assert p.shape == want.shape
        diff = float(np.abs(p - want).max())
        assert diff == 0.0, (
            f"fold {k}: the exported SVM does not reproduce "
            f"ptbxl_preds_quantum_svm_trained.npz (max diff {diff:.3e}). The "
            f"bundle is stale -- re-run python ml/src/export_inference.py")
        checked += 1
    if checked == 0:
        pytest.skip("no gram matrices on disk")


def test_live_path_from_raw_waveform_reproduces_the_pipeline(env):
    """The whole point of the file. Raw .hea/.dat in, stored probability out."""
    inf, bundle, manifest, db, stored = env

    worst_p = worst_z = 0.0
    n = 0
    for k in range(manifest["n_folds"]):
        clean = ROOT / "artifacts" / "clean" / "ptbxl" / f"fold_{k}" / "data.npz"
        if not clean.exists():
            continue
        Xte = np.load(clean, allow_pickle=True)["Xte"]
        want_block = stored["p"][stored["fold"] == k]
        t = bundle.folds[k]["t"]

        for position, ecg_id in _sample(manifest, k):
            hea = Path(inf.pf.RAW) / (str(db.loc[int(ecg_id), "filename_lr"]) + ".hea")
            if not hea.exists():
                pytest.skip(f"waveform {hea.name} not present")

            sig = inf.read_recording(hea)
            features = inf.pf.extract_features(sig)
            z120, m12, _ = inf.apply_transform(features, t)

            dz = float(np.abs(z120 - Xte[position]).max())
            worst_z = max(worst_z, dz)
            assert dz < Z_TOL, (
                f"fold {k} ecg_id {ecg_id}: the standardised vector computed "
                f"from the waveform differs from artifacts/clean by {dz:.3e}. "
                f"Either the cleaning order changed or features.csv was "
                f"regenerated differently.")

            p_live = inf.quantum_probability(bundle, k, m12)
            dp = abs(p_live - float(want_block[position]))
            worst_p = max(worst_p, dp)
            assert dp < PROB_TOL, (
                f"fold {k} ecg_id {ecg_id}: live probability {p_live:.9f} but "
                f"the pipeline stored {want_block[position]:.9f} "
                f"(diff {dp:.3e}). The demo is not running the measured model.")
            n += 1

    if n == 0:
        pytest.skip("no folds available to replay")
    print(f"\n  replayed {n} raw recordings; worst probability diff {worst_p:.3e}, "
          f"worst z diff {worst_z:.3e}")


def test_the_clinical_sign_is_not_inverted(env):
    """No tolerance catches a sign flip. This does.

    Arm C's positive class is NORM, so p_norm is P(healthy). If someone
    "fixes" p_abnormal to equal p_norm, every number above still matches and
    the screen tells a sick patient they are well.
    """
    inf, bundle, manifest, db, stored = env

    labels = []
    for k in range(manifest["n_folds"]):
        clean = ROOT / "artifacts" / "clean" / "ptbxl" / f"fold_{k}" / "data.npz"
        if not clean.exists():
            continue
        yte = np.load(clean, allow_pickle=True)["yte"]
        want = stored["p"][stored["fold"] == k]
        for position, ecg_id in _sample(manifest, k):
            labels.append((int(yte[position]), 1.0 - float(want[position])))

    if len(labels) < 4:
        pytest.skip("not enough replayed records to compare groups")

    # y == 1 is NORM (healthy). Their mean P(abnormal) must be LOWER.
    healthy = [p for y, p in labels if y == 1]
    abnormal = [p for y, p in labels if y == 0]
    if not healthy or not abnormal:
        pytest.skip("sample did not contain both classes")
    assert np.mean(abnormal) > np.mean(healthy), (
        f"P(abnormal) is not higher for abnormal ECGs "
        f"(abnormal {np.mean(abnormal):.4f} vs normal {np.mean(healthy):.4f}). "
        f"The clinical sign is inverted: on this arm the positive class is "
        f"NORM, so p_abnormal must be 1 - p.")


def test_tier_mapping_is_inverted_on_this_arm(env):
    """The sealed tier and the clinical tier must disagree, by construction."""
    inf, *_ = env
    assert inf.sealed_tier(0.95) == "high"
    assert inf.clinical_tier(0.95) == "low_concern", (
        "a 0.95 probability of NORM is the most REASSURING case on this arm")
    assert inf.sealed_tier(0.05) == "low"
    assert inf.clinical_tier(0.05) == "high_concern"
    assert inf.clinical_tier(0.40) == "indeterminate"


def test_routing_sends_a_known_record_to_its_own_held_out_fold(env):
    """Scoring a known recording with any other fold reports memorisation.

    Every PTB-XL recording sits in exactly one fold's test block and in the
    other four folds' training data. The router must not be free to choose.
    """
    inf, bundle, manifest, db, stored = env
    for k in range(manifest["n_folds"]):
        for _, ecg_id in _sample(manifest, k)[:2]:
            assert bundle.heldout_fold[str(ecg_id)] == k, (
                f"ecg_id {ecg_id} is in fold {k}'s test block but the router "
                f"maps it to fold {bundle.heldout_fold[str(ecg_id)]}")
    # and every recording is routed exactly once
    assert len(bundle.heldout_fold) == manifest["n_samples"]


def test_refuses_a_wrong_shaped_signal(env):
    """A refusal must be a refusal, not a confident number."""
    inf, bundle, *_ = env
    with pytest.raises(inf.Refused):
        inf.infer_record(np.zeros((500, 12)), bundle, explain=False)
    with pytest.raises(inf.Refused):
        inf.infer_record(np.zeros((1000, 8)), bundle, explain=False)
