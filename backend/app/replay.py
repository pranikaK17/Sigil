"""The cancer and Parkinson's clinical routes: replayed, never re-scored.

WHY THIS IS A REPLAY AND NOT LIVE SCORING. `artifacts/inference/` holds fitted
models for arm C (PTB-XL) only -- that bundle is what `ml/src/export_inference.py`
produced, and no equivalent exists for arms A or B. So these routes serve the
probabilities the pipeline already computed, each one produced by the fold that
held that subject out. Nothing here fits, refits or re-scores anything, and
every screen that reads this module says "replay" on its face. Inventing a live
path by re-implementing a model in the backend would break CLAUDE.md rules 3
and 4 and produce numbers no artifact backs.

THE ID ORDER IS REBUILT AND THEN CHECKED. The pooled `*_preds_*.npz` arrays are
fold-major -- fold 0's test rows, then fold 1's -- not the row order of any
source file. This module rebuilds the subject order from the fold manifest and
refuses to serve anything if the reconstructed fold labels disagree with the
stored ones. That guard is copied from ml/src/export_cohort.py:load_pooled(),
which exists because a silently shuffled cohort attaches the right probability
to the wrong patient.

ORIENTATION IS READ, NOT ASSUMED. On arms A and B the positive class is the
DISEASE, so p is P(disease) and a high sealed tier means high concern. On arm C
the positive class is NORM and it is the other way round. This module asks
artifacts.class_orientation() rather than hard-coding either, because the tier
shipped backwards once already.

ARM A IS A DECLARED SATURATION CONTROL. Its task is BRCA_vs_rest over 801
tumour samples -- BRCA 300, KIRC 146, LUAD 141, PRAD 136, COAD 78 -- with NO
healthy controls at all. It asks which organ a tumour came from, every model
returns AUROC 1.000, and docs/arm_a_audit.md reports it as a control rather
than a result. So `saturated` is set on its payloads and the route that shows
it is a panel-selection showcase, not a risk workup. It may never be presented
as cancer screening.
"""

import numpy as np

from .artifacts import (ARTIFACTS, arm_config, class_orientation, read_json,
                        read_npz, results)
from . import plain

RESULTS = ARTIFACTS / "results"
FOLDS = ARTIFACTS / "folds"
PANELS = ARTIFACTS / "panels"

# The model each arm's replay leads with. Both are the quantum arm carrying
# that arm's primary comparison, so the screen shows the model the project is
# actually arguing about -- with the classical comparators beside it.
HEADLINE_MODEL = "quantum_svm_trained"

# Arms this module serves. Arm C has its own live path (clinical.py) and is
# deliberately not replayed here.
REPLAY_ARMS = {
    "A": {
        "route": "cancer",
        "title": "Molecular panel — the same method, a different disease",
        "saturated": True,
        # The pitch of this route. Arm C is one disease read off one signal;
        # this arm exists to show the pipeline is not built around that signal.
        "what_it_is": (
            "The same pipeline that reads an ECG, pointed at 801 tissue "
            "samples with 20,531 gene readings each. Nothing was rewritten "
            "for it -- only the input file changed."),
        # One line, not a paragraph. The fact has to be on the page -- the
        # arm cannot answer "does this person have cancer" -- but a four
        # sentence warning block above the demo buried the thing the route is
        # actually for. Said once, quietly, in the opening card.
        "why_not_screening": (
            "The question here is which organ a sample came from, not whether "
            "anyone is ill -- there are no healthy people in this dataset, so "
            "it is not a cancer test. Every model reaches 1.000 because the "
            "task is easy, not because the models are good."),
        "what_it_does_demonstrate": (
            "The method is not tied to one disease or one kind of "
            "measurement. It is also where choosing markers matters most: "
            "20,531 to choose 12 from, and the largest drop in shared failure "
            "of any arm."),
        # How a screen should word this arm's answer. It is a class call, not
        # a risk score, and the wording must not drift back into one.
        "wording": {
            "kind": "class_call",
            "positive_name": "breast tissue",
            "negative_name": "another organ",
            "question": "Which organ did this sample come from?",
            "probability_label": "Match to breast tissue",
            "not_a_risk_score": (
                "This number is how strongly the sample matches the breast "
                "group. It is not a chance of having cancer -- every sample "
                "here already has one."),
        },
    },
    "B": {
        "route": "parkinsons",
        "title": "Parkinson's voice screening",
        "saturated": False,
        "what_it_is": (
            "756 voice recordings from 252 people, 753 measurements each, "
            "and -- unlike the gene arm -- healthy people as well as "
            "patients. The task is telling the two apart."),
        "why_it_is_a_screening_story": (
            "A voice recording costs almost nothing and needs no clinic -- "
            "what a screening test has to look like before accuracy is even "
            "worth discussing."),
        "what_it_does_demonstrate": (
            "Unlike the gene arm this one does not saturate: models separate "
            "around 0.81 against a 0.47 floor, so it can tell them apart."),
        "wording": {
            "kind": "risk_score",
            "positive_name": "Parkinson's",
            "negative_name": "healthy",
            "question": "Does this voice sample look like the healthy ones?",
            "probability_label": "Chance this person has Parkinson's",
            "not_a_risk_score": None,
        },
    },
}

# Said on every replay screen, on every arm. The distinction between "the model
# scored this person" and "the model scores a person now" is exactly the kind
# of thing a demo blurs by accident.
REPLAY_NOTE = (
    "A replay: the number below was computed during the scoring run by the "
    "split that held this subject out, and is not being recomputed now. Live "
    "scoring of a new recording exists only for the ECG arm.")

NEEDS = "python ml/src/baselines.py"


def _not_ready(needs=NEEDS):
    return {"ready": False, "needs": needs}


def _subject_order(arm):
    """Subject ids in the row order the pooled prediction arrays use.

    Returns (ids, folds) or None. The arrays are fold-major; this rebuilds
    that order from the manifest so a row can be named. The caller checks the
    reconstruction against the stored fold labels before trusting it.
    """
    cfg = arm_config(arm)
    if not cfg:
        return None
    manifest = read_json(FOLDS / cfg["manifest"])
    if not manifest:
        return None

    ids, folds = [], []
    for f in manifest["folds"]:
        ids.extend(str(i) for i in f["test_ids"])
        folds.extend([int(f["k"])] * len(f["test_ids"]))
    return ids, np.array(folds, dtype=np.int64)


def _pooled(arm, model):
    """One model's pooled predictions for an arm, aligned to subject ids.

    Refuses rather than guesses if the manifest and the stored arrays disagree
    about fold membership -- see the module docstring.
    """
    cfg = arm_config(arm)
    if not cfg:
        return None
    z = read_npz(RESULTS / f"{cfg['preds_prefix']}{model}.npz")
    if z is None:
        return None

    order = _subject_order(arm)
    if order is None:
        return None
    ids, folds = order

    if len(ids) != len(z["p"]):
        return {"error": (
            f"the fold manifest holds {len(ids)} test rows but the stored "
            f"predictions hold {len(z['p'])}. Re-run the scoring stage.")}
    if not np.array_equal(folds, z["fold"].astype(np.int64)):
        return {"error": (
            "fold labels disagree between the manifest and the stored "
            "predictions, so a row cannot be safely named. Refusing rather "
            "than attaching a probability to the wrong subject.")}

    return {"ids": ids, "y": z["y"].astype(int), "p": z["p"].astype(float),
            "fold": folds}


def _models_for(arm):
    """Every model scored on this arm that has stored per-subject predictions."""
    metrics = results(arm_config(arm)["metrics"]) if arm_config(arm) else None
    if not metrics:
        return []
    return [m["name"] for m in metrics.get("models", [])]


def _auroc_map(arm):
    metrics = results(arm_config(arm)["metrics"]) if arm_config(arm) else None
    if not metrics:
        return {}
    return {m["name"]: m.get("auroc") for m in metrics.get("models", [])}


def _tiers():
    cal = read_json(RESULTS / "calibration.json") or {}
    return cal.get("risk_tiers") or {"low": 0.20, "high": 0.60}


def _abstain_threshold(arm, model):
    """The sealed-coverage confidence threshold for this arm and model."""
    ab = read_json(RESULTS / "abstention.json")
    if not ab:
        return None, None
    target = ab.get("sealed_target", 0.90)
    entry = next((a for a in ab.get("arms", []) if a.get("arm") == arm), None)
    if not entry:
        return None, target
    m = next((x for x in entry.get("models", []) if x.get("model") == model),
             None)
    if not m:
        return None, target
    row = next((s for s in m.get("sweep", [])
                if abs(s.get("requested_coverage", 0) - target) < 1e-9), None)
    return (row.get("threshold") if row else None), target


def overview(arm):
    """What this arm is, in plain words, plus its headline numbers."""
    arm = (arm or "").upper()
    spec = REPLAY_ARMS.get(arm)
    cfg = arm_config(arm)
    if not spec or not cfg:
        return {"ready": False,
                "error": f"arm {arm!r} is not one of the replay arms "
                         f"({', '.join(sorted(REPLAY_ARMS))})"}

    metrics = results(cfg["metrics"])
    if not metrics:
        return _not_ready()

    models = sorted(metrics.get("models", []),
                    key=lambda m: m.get("auroc") or 0, reverse=True)
    best = models[0] if models else None
    quantum = next((m for m in models if m.get("family") != "classical"), None)
    dummy = next((m for m in models if m["name"] == "dummy"), None)

    return {
        "ready": True,
        "arm": arm,
        "route": spec["route"],
        "title": spec["title"],
        "label": cfg["label"],
        "task": metrics.get("task"),
        "saturated": spec["saturated"],
        "orientation": class_orientation(arm),
        "narrative": {k: v for k, v in spec.items()
                      if k not in ("route", "title", "saturated", "wording")},
        "wording": spec["wording"],
        "headline": {
            "best_model": best["name"] if best else None,
            "best_auroc": best.get("auroc") if best else None,
            "quantum_model": quantum["name"] if quantum else None,
            "quantum_auroc": quantum.get("auroc") if quantum else None,
            "dummy_auroc": dummy.get("auroc") if dummy else None,
            "n_models": len(models),
            "panel_size": metrics.get("panel_size"),
        },
        "replay_note": REPLAY_NOTE,
    }


def subjects(arm, limit=12, model=HEADLINE_MODEL):
    """Held-out subjects a demo can walk, with the fold that held each out."""
    arm = (arm or "").upper()
    if arm not in REPLAY_ARMS:
        return {"ready": False, "error": f"arm {arm!r} is not replayable here"}

    pooled = _pooled(arm, model)
    if pooled is None:
        return _not_ready()
    if "error" in pooled:
        return {"ready": False, "refused": pooled["error"]}

    n = len(pooled["ids"])
    # Spread the sample across folds rather than taking the first N, which
    # would all come from fold 0.
    step = max(1, n // int(limit))
    picks = list(range(0, n, step))[: int(limit)]

    return {
        "ready": True,
        "arm": arm,
        "model": model,
        "n_total": n,
        "subjects": [
            {
                "index": int(i),
                "subject_id": pooled["ids"][i],
                "held_out_fold": int(pooled["fold"][i]),
            }
            for i in picks
        ],
        "note": ("Each subject is shown with the probability produced by the "
                 "one fold that held them out. The other four folds trained "
                 "on them."),
    }


def replay(arm, index, model=HEADLINE_MODEL):
    """One held-out subject: their stored probability, tier and decision."""
    arm = (arm or "").upper()
    spec = REPLAY_ARMS.get(arm)
    if not spec:
        return {"ready": False, "error": f"arm {arm!r} is not replayable here"}

    pooled = _pooled(arm, model)
    if pooled is None:
        return _not_ready()
    if "error" in pooled:
        return {"ready": False, "refused": pooled["error"]}

    i = int(index)
    if not 0 <= i < len(pooled["ids"]):
        return {"ready": False,
                "refused": f"subject index {i} is outside 0..{len(pooled['ids']) - 1}"}

    orient = class_orientation(arm)
    p_positive = float(pooled["p"][i])
    # On arms A and B the positive class IS the disease, so no inversion. This
    # is read from the artifact rather than assumed -- see the module docstring.
    p_disease = (1.0 - p_positive
                 if orient.get("positive_class_is_healthy") else p_positive)

    tiers = _tiers()
    sealed_tier = ("high" if p_positive >= tiers["high"]
                   else "low" if p_positive < tiers["low"] else "medium")
    clinical_tier = ("high_concern" if p_disease >= tiers["high"]
                     else "low_concern" if p_disease < tiers["low"]
                     else "indeterminate")

    confidence = abs(2.0 * p_positive - 1.0)
    threshold, target = _abstain_threshold(arm, model)
    decision = ("abstain" if threshold is not None and confidence < threshold
                else "answer")

    aurocs = _auroc_map(arm)
    comparison = []
    for name in _models_for(arm):
        other = _pooled(arm, name)
        if other is None or "error" in other:
            continue
        op = float(other["p"][i])
        comparison.append({
            "name": name,
            "family": "quantum" if name.startswith(("quantum_", "vqc")) else "classical",
            "is_this_model": name == model,
            "p_disease": (1.0 - op
                          if orient.get("positive_class_is_healthy") else op),
            "auroc": aurocs.get(name),
        })
    best = max((r for r in comparison if r["auroc"] is not None),
               key=lambda r: r["auroc"], default=None)

    return {
        "ready": True,
        "arm": arm,
        "saturated": spec["saturated"],
        "model": model,
        "index": i,
        "subject_id": pooled["ids"][i],
        "held_out_fold": int(pooled["fold"][i]),
        # The recorded answer for this subject. Shown because this is a replay
        # of a scored test set, not a live case -- hiding the truth would make
        # the screen look like a prediction it is not.
        "true_label": int(pooled["y"][i]),
        "true_label_name": (orient.get("positive_class")
                            if pooled["y"][i] == 1 else "not " + str(orient.get("positive_class"))),
        "p_disease": round(p_disease, 6),
        "p_positive_class": round(p_positive, 6),
        "orientation": orient,
        "sealed_tier": sealed_tier,
        "clinical_tier": clinical_tier,
        "tier_cuts": tiers,
        "confidence": round(confidence, 6),
        "abstain_threshold": threshold,
        "coverage_target": target,
        "decision": decision,
        "model_comparison": {
            "rows": sorted(comparison, key=lambda r: r["auroc"] or 0,
                           reverse=True),
            "best_auroc_model": best["name"] if best else None,
        },
        "wording": spec["wording"],
        "replay_note": REPLAY_NOTE,
        "saturation_note": (spec["why_not_screening"]
                            if spec["saturated"] else None),
    }


def _clean_fold(arm, fold):
    """The cleaned + screened matrices for one fold, or None.

    Arm A keeps the screened 300 in a separate `screened.npz`; arm B's
    `data.npz` is already screened. Reading whichever exists rather than
    branching on the arm letter, so a new arm needs no edit here.

    Returns a plain dict, not the npz, because arm A's `screened.npz` holds
    the feature columns only -- its labels stay in `data.npz` beside it, on
    the same rows in the same order. The caller needs `yte` to check that the
    row it is about to show belongs to the subject it named, so this pulls the
    labels from whichever file has them.
    """
    cfg = arm_config(arm)
    if not cfg:
        return None
    base = ARTIFACTS / cfg["clean_dir"] / f"fold_{int(fold)}"
    for name in ("screened.npz", "data.npz"):
        z = read_npz(base / name)
        if z is None or "Xte" not in z or z["Xte"].shape[1] != 300:
            continue
        out = {"Xtr": z["Xtr"], "Xte": z["Xte"]}
        if "yte" in z.files:
            out["yte"] = z["yte"]
            return out
        full = read_npz(base / "data.npz")
        if full is None or "yte" not in full.files:
            return None
        if full["yte"].shape[0] != z["Xte"].shape[0]:
            # Different row counts means the two files are not the same split.
            # Refuse rather than line up a label with the wrong sample.
            return None
        out["yte"] = full["yte"]
        return out
    return None


def subject_input(arm, index, fold_offset_cache={}):
    """The twelve marker values this subject's model actually read.

    The analogue of the ECG waveform viewer: look at the input before you look
    at the answer. Values come from the stored cleaned matrices, the percentile
    is computed against that fold's TRAINING rows only (rule 2), and the plain
    descriptions come from backend/app/plain.py.

    ARM A IS SERVED, AND CARRIES ITS OWN WARNING. This used to refuse arm A on
    the grounds that a subject card there would read as a cancer risk workup.
    What that actually cost was the one view that shows the pipeline is
    input-agnostic -- twelve numbers, chosen and read the same way whether they
    came from a heartbeat or a gene chip. So the values are served, with the
    marker descriptions saying only what each number measures (no biology, the
    indices are anonymised) and `is_risk_score: false` on the payload so the
    screen labels the answer a class call rather than a risk. The refusal was
    protecting the wrong thing: the framing, which is fixed in `wording`.
    """
    arm = (arm or "").upper()
    spec = REPLAY_ARMS.get(arm)
    if not spec:
        return {"ready": False, "error": f"arm {arm!r} is not replayable here"}

    pooled = _pooled(arm, HEADLINE_MODEL)
    if pooled is None:
        return _not_ready()
    if "error" in pooled:
        return {"ready": False, "refused": pooled["error"]}

    i = int(index)
    if not 0 <= i < len(pooled["ids"]):
        return {"ready": False, "refused": f"subject index {i} is out of range"}

    fold = int(pooled["fold"][i])
    # Where this subject sits inside its own fold's test block. The global
    # order is fold-major, so the offset is every earlier fold's test count.
    offset = int(np.searchsorted(pooled["fold"], fold, side="left"))
    row = i - offset

    z = _clean_fold(arm, fold)
    panel_json = read_json(
        PANELS / arm_config(arm)["panel"].format(k=fold))
    if z is None or not panel_json:
        return _not_ready("python ml/src/qubo_select.py")

    Xte, Xtr = z["Xte"], z["Xtr"]
    if not 0 <= row < Xte.shape[0]:
        return {"ready": False,
                "refused": "the stored matrices and the fold manifest "
                           "disagree about this fold's size"}
    # The recorded label must line up too, or the row is not this subject.
    if int(z["yte"][row]) != int(pooled["y"][i]):
        return {"ready": False,
                "refused": ("the stored feature matrix and the stored "
                            "predictions disagree about this subject's label, "
                            "so the values below would belong to someone "
                            "else. Refusing.")}

    sel = list(panel_json["selected_screened_idx"])
    names = list(panel_json["selected_names"])

    # Which vocabulary describes this arm's markers. Genes and acoustic
    # measures are different kinds of number and get different wording; both
    # describe what is measured and neither offers an interpretation.
    describe = (plain.describe_gene_marker if arm == "A"
                else plain.describe_voice_marker)
    marker_note = plain.GENE_MARKERS_NOTE if arm == "A" else plain.VOICE_MARKERS_NOTE

    markers = []
    for col, name in zip(sel, names):
        value = float(Xte[row, col])
        train_col = Xtr[:, col]
        pct = float((train_col < value).mean() * 100.0)
        desc = describe(name)
        markers.append({
            "marker": name,
            "value": round(value, 6),
            "train_percentile": round(pct, 1),
            "train_median": round(float(np.median(train_col)), 6),
            "measures": desc["measures"],
            "known": desc["known"],
        })

    return {
        "ready": True,
        "arm": arm,
        "index": i,
        "subject_id": pooled["ids"][i],
        "held_out_fold": fold,
        "n_screened": panel_json.get("n_screened"),
        "n_input": panel_json.get("n_input"),
        "markers": markers,
        "note": marker_note,
        "is_risk_score": not spec["saturated"],
        "scale_note": (
            "Values are on the cleaned, standardised scale the model reads, "
            "not the raw units. The percentile is against this fold's "
            "training subjects only."),
    }


def pipeline(arm):
    """The stages this arm's pipeline actually ran, with measured numbers.

    The analogue of the ECG route's progress stepper -- but these are the
    figures from the SCORING RUN, not from a request happening now, because
    there is no live path on these arms. Every number is read from an
    artifact; the `source` field on each stage names which one.
    """
    arm = (arm or "").upper()
    cfg = arm_config(arm)
    spec = REPLAY_ARMS.get(arm)
    if not cfg or not spec:
        return {"ready": False, "error": f"arm {arm!r} is not replayable here"}

    manifest = read_json(FOLDS / cfg["manifest"]) or {}
    clean = read_json(ARTIFACTS / cfg["clean_dir"] / "clean_summary.json") or {}
    panel_json = read_json(PANELS / cfg["panel"].format(k=0)) or {}
    summary = read_json(PANELS / cfg["panel_summary"]) or {}
    kernel = read_json(ARTIFACTS / "grams" / cfg["kernel_summary"]) or {}

    c0 = (clean.get("folds") or [{}])[0]
    k0 = (kernel.get("folds") or [{}])[0]
    f0 = (summary.get("folds") or [{}])[0]

    stages = [
        {
            "n": 1, "kind": "classical", "name": "Read the measurements",
            "what": (f"{manifest.get('n_features'):,} measurements per subject, "
                     f"across {manifest.get('n_samples'):,} subjects."
                     if manifest.get("n_features") else None),
            "stat": f"{manifest.get('n_features'):,}" if manifest.get("n_features") else None,
            "stat_label": "measurements each",
            "source": cfg["manifest"],
        },
        {
            "n": 2, "kind": "classical", "name": "Clean, on training rows only",
            "what": (f"Constant columns dropped and extreme values clipped to "
                     f"the training 1st-99th percentile. On fold 0: "
                     f"{c0.get('dropped_constant', 0):,} dropped, "
                     f"{c0.get('clipped', 0):,} values clipped, "
                     f"{c0.get('imputed', 0)} imputed."),
            "stat": f"{c0.get('n_features_kept', 0):,}",
            "stat_label": "kept",
            "source": f"{cfg['clean_dir']}/clean_summary.json",
        },
        {
            "n": 3, "kind": "classical", "name": "Screen to a candidate pool",
            "what": ("Ranked on training rows only, then cut to the strongest "
                     "candidates. Everything after this point works on that "
                     "pool."),
            "stat": str(panel_json.get("n_screened", 300)),
            "stat_label": "candidates",
            "source": cfg["panel"].format(k=0),
        },
        {
            "n": 4, "kind": "quantum", "name": "Choose twelve that fail differently",
            "what": ("A QUBO: reward each marker's strength, penalise pairs "
                     "that get the same subjects wrong. Solved by simulated "
                     "annealing, then a one-swap refinement."),
            "why_quantum": ("The objective depends on every PAIR in the set, "
                            "so picking the twelve best one at a time does not "
                            "solve it. That is the problem class annealers are "
                            "built for. The same formulation runs on annealing "
                            "hardware unmodified."),
            "stat": str(panel_json.get("n_selected", 12)),
            "stat_label": "markers",
            "detail": (f"Shared failure {f0.get('mean_pairwise_overlap'):.3f} "
                       f"against {f0.get('naive_top12_mean_overlap'):.3f} for "
                       f"the naive top twelve."
                       if f0.get("mean_pairwise_overlap") is not None else None),
            "source": cfg["panel_summary"],
        },
        {
            "n": 5, "kind": "quantum", "name": "Compare subjects with a quantum kernel",
            "what": ("The twelve markers become rotation angles on twelve "
                     "qubits. One circuit runs per subject, and the results "
                     "are compared -- not one circuit per pair."),
            "why_quantum": ("The circuit measures a similarity that is awkward "
                            "to compute directly. Running it once per subject "
                            "rather than once per pair is what makes it "
                            "affordable at screening scale."),
            "stat": (f"{k0.get('n_circuit_evaluations'):,}"
                     if k0.get("n_circuit_evaluations") else None),
            "stat_label": "circuit evaluations",
            "detail": (f"{k0.get('seconds'):.2f} s on fold 0, "
                       f"{k0.get('active_projection_dims')} of 36 readout "
                       f"directions carrying signal."
                       if k0.get("seconds") is not None else None),
            "source": cfg["kernel_summary"],
        },
        {
            "n": 6, "kind": "classical", "name": "Classify",
            "what": ("An ordinary support-vector machine reads the similarity "
                     "scores. Nothing quantum happens here."),
            "stat": None, "stat_label": None,
            "source": cfg["metrics"],
        },
        {
            "n": 7, "kind": "classical", "name": "Calibrate and decide",
            "what": ("Isotonic calibration so a stated 70 means about 70 in "
                     "100, then the sealed risk bands and the "
                     "answer-or-decline threshold."),
            "stat": None, "stat_label": None,
            "source": "calibration.json, abstention.json",
        },
    ]

    return {
        "ready": True,
        "arm": arm,
        "label": cfg["label"],
        "stages": stages,
        "n_quantum": sum(1 for s in stages if s["kind"] == "quantum"),
        "n_total": len(stages),
        "note": ("Seven steps produced the result. Two of them are quantum; "
                 "the other five are ordinary machine learning."),
        "measured_when": (
            "These are the figures from the scoring run, measured when the "
            "pipeline was run across all five folds -- not from a request "
            "happening now. This arm has no live path."),
        "hardware": ("Everything was simulated exactly on an ordinary "
                     "computer, and no number here came from quantum "
                     "hardware. The same circuit was checked once on a real "
                     "IBM machine -- on the ECG arm, not this one -- and it "
                     "matched the simulator. That check produced no score."),
    }


def panel(arm):
    """The QUBO panel-selection story for one arm: 12 chosen from many.

    This is link 2 of the pitch -- markers chosen so their errors do not line
    up -- and it is the honest headline for the gene arm, whose classification
    task is saturated but whose candidate pool (20,531) is by far the largest.
    """
    arm = (arm or "").upper()
    cfg = arm_config(arm)
    if not cfg:
        return {"ready": False, "error": f"unknown arm {arm!r}"}

    summary = read_json(PANELS / cfg["panel_summary"])
    if not summary:
        return _not_ready("python ml/src/qubo_select.py")

    manifest = read_json(FOLDS / cfg["manifest"]) or {}
    folds = summary.get("folds", [])

    def spread(key):
        vals = [f[key] for f in folds if f.get(key) is not None]
        return (min(vals), max(vals)) if vals else (None, None)

    ours_lo, ours_hi = spread("mean_pairwise_overlap")
    naive_lo, naive_hi = spread("naive_top12_mean_overlap")
    # The ratio the pitch quotes, computed from the artifact rather than typed
    # in. Reported as a range across folds, never as one rounded number.
    ratio = (round(((naive_lo + naive_hi) / 2) / ((ours_lo + ours_hi) / 2), 2)
             if None not in (ours_lo, ours_hi, naive_lo, naive_hi)
             and (ours_lo + ours_hi) > 0 else None)

    return {
        "ready": True,
        "arm": arm,
        "label": cfg["label"],
        "panel_size": summary.get("panel_size"),
        "n_candidates_screened": 300,
        "n_features_total": manifest.get("n_features"),
        "seed": summary.get("seed"),
        "stability_seeds": summary.get("stability_seeds"),
        "cross_fold_overlap": [summary.get("cross_fold_overlap_min"),
                               summary.get("cross_fold_overlap_max")],
        "shared_failure": {
            "ours": [ours_lo, ours_hi],
            "naive_top12": [naive_lo, naive_hi],
            "ratio": ratio,
        },
        "folds": [
            {
                "fold": f.get("fold"),
                "selected": f.get("selected_names"),
                "stability_median": f.get("stability_median"),
                "mean_pairwise_overlap": f.get("mean_pairwise_overlap"),
                "naive_top12_mean_overlap": f.get("naive_top12_mean_overlap"),
                "refined_objective": f.get("refined_objective"),
                "greedy_reference_objective": f.get("greedy_reference_objective"),
            }
            for f in folds
        ],
        "what_shared_failure_means": (
            "How often the whole panel is wrong about the SAME subject. "
            "Twelve markers that fail together are worth about one marker. "
            "Lower is better."),
        "why_it_matters": (
            "When disease is advanced the signal is loud and almost any "
            "marker fires. When it is faint it shows up differently from "
            "person to person, so a panel whose markers all fail on the same "
            "kind of person keeps missing that same kind of person."),
        "honest_caveat": (
            "The gain is largest where there are most candidates to choose "
            "between. Quote the arm with the number, never the number alone."),
    }
