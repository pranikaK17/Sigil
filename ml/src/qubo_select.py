"""
Stage 5 -- Panel selection.  300 candidates -> 12 markers per fold.  [QUANTUM]

    python ml/src/qubo_select.py

The idea, in one sentence: pick markers the way you would build an investment
portfolio -- reward each one for being individually informative, but penalise
pairs that lose money on the same day. Here "the same day" means the same
patient. Two markers can look barely correlated in their raw values and still
be wrong about exactly the same people, and a panel built from those is a panel
that fails all at once in a clinic.

What gets built, per fold, using TRAINING ROWS ONLY:

  strength s   (300,)      2 * |AUROC - 0.5| for a single-feature logistic
                           regression, scored by 3-fold CV inside the training
                           rows. 0 = coin flip, 1 = perfect.
  error L      (n_tr, 300) per-patient log-loss under each of those 300
                           single-feature models, from out-of-fold predictions.
  overlap O    (300, 300)  |Pearson correlation| between the columns of L,
                           diagonal zeroed. This is the shared-failure matrix
                           and it is the whole point of the method.

Then minimise, over a binary vector x saying which markers are in the panel:

    -alpha * s'x  +  beta * x'Ox  +  gamma * (sum(x) - 12)^2
     ^ want strong  ^ punish shared   ^ force exactly 12
                      failure

gamma is set large enough that the cardinality term always wins, so the solver
cannot buy a better score by returning 11 or 13 markers.

Solved with neal.SimulatedAnnealingSampler, then polished by a 1-swap local
search. This is the same QUBO a D-Wave annealer or a QAOA circuit would take,
with no reformulation -- that is why the problem is posed this way rather than
as a greedy ranking.

BE HONEST ABOUT THE SOLVER. The annealer alone reaches an objective of roughly
-0.8 on this data and returns a nearly different panel every seed; the local
search takes it to roughly -5.8, better than a greedy classical pass at -5.2,
and a stable core of markers then reappears seed after seed. So the classical
postprocessing is doing a large share of the optimisation. Propose-then-polish
is normal practice in hybrid solvers; reporting the polished number as though
the annealer produced it is not. panel_summary.json therefore records
raw_anneal, refined and greedy_reference side by side, and any slide quoting
one of them must quote all three.

Stability: the whole solve is repeated with 20 different seeds and we record
how often each marker is chosen. A panel that changes completely between seeds
is not a panel, it is noise, and the printed frequency is how you find out.

Also writes three cheap comparison panels (mRMR, L1-logistic, random) so the
Day 5 selector comparison is a read rather than a re-run. They are sealed in
commitment/protocol.yaml under feature_paths.

Writes artifacts/panels/fold_k.json  and  artifacts/panels/fold_k.npz

Expect to see: one "fold k: chose 12 markers" line per fold, each followed by a
stability line where the median frequency is well above 10 of 20.
"""

import numpy as np
import neal
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict  # inner-cv: training rows only
from sklearn.metrics import roc_auc_score

from common import CLEAN_DIR, PANELS_DIR, SEED, load_manifest, need_file, rel, write_json

PANEL_SIZE = 12          # sealed in commitment/protocol.yaml
ALPHA = 1.0              # weight on marker strength
BETA = 1.0               # weight on shared failure
NUM_READS = 500          # annealing reads for the panel we keep
STABILITY_SEEDS = 20     # re-solves used only to measure stability
STABILITY_READS = 100    # cheaper reads for those re-solves
INNER_FOLDS = 3          # CV depth inside the training rows
EPS = 1e-12


def strength_and_errors(Xtr, ytr):
    """Per-marker strength s and the per-patient error matrix L.

    Both come from single-feature logistic regressions scored by 3-fold CV
    *inside the training rows*. Nothing here has seen calibration or test data.
    """
    n_samples, n_features = Xtr.shape
    s = np.zeros(n_features)
    L = np.zeros((n_samples, n_features))

    # Splits Xtr only. Calibration and test rows are not in this function's
    # arguments, so they cannot leak into a strength score or a loss column.
    cv = StratifiedKFold(n_splits=INNER_FOLDS, shuffle=True, random_state=SEED)  # inner-cv: training rows only

    for j in range(n_features):
        col = Xtr[:, j : j + 1]
        model = LogisticRegression(max_iter=200, random_state=SEED)
        # Out-of-fold probabilities: every training patient gets a prediction
        # from a model that did not see them.
        p = cross_val_predict(model, col, ytr, cv=cv, method="predict_proba")[:, 1]
        p = np.clip(p, EPS, 1 - EPS)

        s[j] = 2.0 * abs(roc_auc_score(ytr, p) - 0.5)
        # log-loss for this patient under this marker: big when the marker is
        # confidently wrong about them.
        L[:, j] = -(ytr * np.log(p) + (1 - ytr) * np.log(1 - p))

    return s, L


def overlap_matrix(L):
    """|Pearson correlation| between columns of L, diagonal zeroed.

    High O[i, j] means markers i and j tend to be wrong about the same
    patients -- exactly the redundancy a naive top-12 ranking cannot see.
    """
    sd = L.std(axis=0)
    dead = sd < EPS                  # a marker with identical loss everywhere
    Ls = (L - L.mean(axis=0)) / np.where(dead, 1.0, sd)
    O = np.abs(Ls.T @ Ls) / L.shape[0]
    O[dead, :] = 0.0
    O[:, dead] = 0.0
    np.fill_diagonal(O, 0.0)
    return O


def rescale(s, O):
    """Put strength and overlap on the same scale before building the QUBO.

    This is not cosmetic. A simulated annealer picks its temperature schedule
    from the size of the coefficients it is given. In raw units s is about 1
    and the typical O is about 0.1, while the cardinality penalty needs
    coefficients in the hundreds -- so the solver spends its whole schedule
    satisfying "exactly 12" and treats the part we actually care about as
    rounding error. Measured on fold 0: the raw-scale QUBO returned an
    objective of +1.06 where a greedy classical pass reached -5.16.

    Dividing s by its maximum and O by its 95th percentile puts both near 1,
    which lets gamma be about 13 instead of about 26 with far smaller
    coefficients underneath it. The 95th percentile rather than the maximum
    because a single near-duplicate pair of markers should not set the scale
    for all 45,000 pairs.
    """
    s_scale = max(float(s.max()), EPS)
    o_scale = max(float(np.percentile(O, 95)), EPS)
    return s / s_scale, O / o_scale, s_scale, o_scale


def build_qubo(s, O, k=PANEL_SIZE):
    """Assemble the QUBO dictionary neal expects. Expects rescaled s and O.

    Expanding the objective for binary x (so x_i^2 == x_i):

        (sum(x) - k)^2  =  sum_i x_i  +  2 * sum_{i<j} x_i x_j  - 2k sum_i x_i + k^2
        x'Ox            =  2 * sum_{i<j} O_ij x_i x_j            (O symmetric, zero diagonal)

    The k^2 is a constant and is dropped -- it shifts every energy equally and
    cannot change which panel wins.
    """
    n = s.size
    # Large enough that breaking the count of 12 costs more than any realistic
    # gain from strength or overlap, and no larger. Without a penalty at all
    # the solver returns all 300 markers; with an oversized one it returns 12
    # arbitrary markers.
    gamma = ALPHA * float(s.max()) + BETA * float(np.percentile(O, 95)) * k

    Q = {}
    diag = -ALPHA * s + gamma * (1.0 - 2.0 * k)
    for i in range(n):
        Q[(i, i)] = float(diag[i])

    off = 2.0 * BETA * O + 2.0 * gamma      # the constant 2*gamma is the pair term of (sum x)^2
    iu, ju = np.triu_indices(n, k=1)
    for i, j in zip(iu, ju):
        Q[(int(i), int(j))] = float(off[i, j])

    return Q, gamma


def objective(x_idx, s, O):
    """Value of the two meaningful terms for a chosen index set (no penalty)."""
    idx = np.asarray(sorted(x_idx), dtype=int)
    return float(-ALPHA * s[idx].sum() + BETA * O[np.ix_(idx, idx)].sum())


def repair(chosen, s, O, k=PANEL_SIZE):
    """Force the panel to exactly k markers if the annealer misses the count.

    With gamma set as above this is rare, but "rare" is not "never" and a panel
    of 11 would silently break every downstream shape assumption. Greedy and
    deterministic so the repair is reproducible.
    """
    chosen = set(int(i) for i in chosen)
    while len(chosen) > k:
        worst = max(chosen, key=lambda i: objective(chosen, s, O) - objective(chosen - {i}, s, O))
        chosen.remove(worst)
    if len(chosen) < k:
        rest = [i for i in range(s.size) if i not in chosen]
        while len(chosen) < k:
            best = min(rest, key=lambda i: objective(chosen | {i}, s, O))
            chosen.add(best)
            rest.remove(best)
    return sorted(chosen)


def refine(chosen, s, O, k=PANEL_SIZE):
    """Best-improvement 1-swap local search until no single swap helps.

    Why this exists: the annealer proposes, this polishes. On its own neal
    lands around -0.8 on this problem and its panel changes almost completely
    between seeds; refined, it lands around -5.8 -- better than greedy -- and a
    stable core of markers reappears seed after seed.

    Be straight about the split. This is classical postprocessing doing real
    optimisation work, which is why panel_summary.json records the annealer's
    objective and the refined objective separately, and why the deck must too.
    Proposing with an annealer and polishing classically is ordinary practice
    in hybrid solvers -- what is not ordinary is quietly reporting the polished
    number as the annealer's.

    Deltas are computed incrementally rather than by re-scoring the panel, so a
    full pass is a handful of vector operations instead of ~3,500 scores.
    """
    chosen = sorted(int(i) for i in chosen)
    while True:
        best_delta, best_swap = -1e-12, None
        for out in chosen:
            rest = [i for i in chosen if i != out]
            # Cost of the marker leaving, and of every candidate that could
            # take its place, measured against the 11 markers that stay.
            rest_overlap = 2.0 * BETA * O[:, rest].sum(axis=1)
            delta = (-ALPHA * s + rest_overlap) - (-ALPHA * s[out] + rest_overlap[out])
            delta[chosen] = np.inf                    # cannot swap in a member
            cand = int(np.argmin(delta))
            if delta[cand] < best_delta:
                best_delta, best_swap = float(delta[cand]), (out, cand)
        if best_swap is None:
            return chosen
        out, cand = best_swap
        chosen = sorted([i for i in chosen if i != out] + [cand])


def greedy(s, O, k=PANEL_SIZE):
    """Classical reference panel: strongest marker, then whatever helps most.

    Not used for anything downstream. It exists so panel_summary.json can say
    what a five-line classical heuristic achieves on the same objective, which
    is the first thing a judge should ask about a quantum optimiser.
    """
    chosen = [int(np.argmax(s))]
    while len(chosen) < k:
        rest = [i for i in range(s.size) if i not in chosen]
        chosen.append(min(rest, key=lambda i: objective(chosen + [i], s, O)))
    return sorted(chosen)


def solve(Q, s, O, seed, num_reads):
    """Anneal, force the count to 12, then refine. Returns both objectives."""
    sampler = neal.SimulatedAnnealingSampler()
    sampleset = sampler.sample_qubo(Q, num_reads=num_reads, seed=seed)
    raw = repair([i for i, bit in sampleset.first.sample.items() if bit == 1], s, O)
    polished = refine(raw, s, O)
    return polished, objective(raw, s, O), objective(polished, s, O)


# --- comparison panels, so Day 5's selector comparison is a lookup ----------

def panel_mrmr(s, Xtr, k=PANEL_SIZE):
    """Greedy mRMR: strongest marker first, then maximise relevance minus the
    mean absolute correlation to what is already in the panel."""
    C = np.abs(np.corrcoef(Xtr, rowvar=False))
    C = np.nan_to_num(C, nan=0.0)
    chosen = [int(np.argmax(s))]
    while len(chosen) < k:
        rest = [i for i in range(s.size) if i not in chosen]
        score = [s[i] - C[i, chosen].mean() for i in rest]
        chosen.append(rest[int(np.argmax(score))])
    return sorted(chosen)


def panel_lasso(Xtr, ytr, k=PANEL_SIZE):
    """L1-penalised logistic regression, C tightened until <= k markers survive."""
    for C in (1.0, 0.3, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001):
        model = LogisticRegression(penalty="l1", solver="liblinear", C=C,
                                   max_iter=500, random_state=SEED)
        model.fit(Xtr, ytr)
        coef = np.abs(model.coef_[0])
        if np.count_nonzero(coef) <= k:
            break
    return sorted(int(i) for i in np.argsort(coef)[::-1][:k])


def main() -> None:
    manifest = load_manifest()
    PANELS_DIR.mkdir(parents=True, exist_ok=True)

    chosen_names_per_fold = []
    per_fold = []

    for k in range(manifest["n_folds"]):
        screened_path = need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz",
                                  "python ml/src/screen.py")
        d = np.load(screened_path, allow_pickle=True)
        clean = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean.py"), allow_pickle=True)

        Xtr, ytr = d["Xtr"], clean["ytr"]
        names = np.array([str(n) for n in d["feature_names"]])
        orig_idx = d["orig_idx"]

        s, L = strength_and_errors(Xtr, ytr)
        O = overlap_matrix(L)
        # Solve in rescaled units; report overlaps below in raw units, which
        # are the interpretable ones.
        sn, On, s_scale, o_scale = rescale(s, O)
        Q, gamma = build_qubo(sn, On)

        chosen, raw_obj, refined_obj = solve(Q, sn, On, seed=SEED, num_reads=NUM_READS)
        greedy_obj = objective(greedy(sn, On), sn, On)

        # Stability: re-solve with 20 different seeds and count how often each
        # marker reappears. This is the honest answer to "would you get the
        # same panel tomorrow?"
        freq = np.zeros(s.size, dtype=int)
        for t in range(STABILITY_SEEDS):
            panel_t, _, _ = solve(Q, sn, On, seed=SEED + 1 + t, num_reads=STABILITY_READS)
            for i in panel_t:
                freq[i] += 1

        chosen_freq = freq[chosen]
        naive_top12 = sorted(int(i) for i in np.argsort(s)[::-1][:PANEL_SIZE])

        alternatives = {
            "mrmr_12": panel_mrmr(s, Xtr),
            "lasso_12": panel_lasso(Xtr, ytr),
            "random_12": sorted(int(i) for i in
                                np.random.default_rng(SEED + k).choice(s.size, PANEL_SIZE, replace=False)),
            "naive_top12": naive_top12,
        }

        payload = {
            "fold": k,
            "selected": [int(v) for v in orig_idx[chosen]],
            "selected_names": [names[i] for i in chosen],
            "selected_screened_idx": [int(i) for i in chosen],
            "stability": {names[i]: int(freq[i]) for i in chosen},
            "stability_seeds": STABILITY_SEEDS,
            "n_input": int(manifest["n_features"]),
            "n_screened": int(Xtr.shape[1]),
            "n_selected": PANEL_SIZE,
            "strength": {names[i]: float(s[i]) for i in chosen},
            "mean_pairwise_overlap": float(O[np.ix_(chosen, chosen)].sum()
                                           / (PANEL_SIZE * (PANEL_SIZE - 1))),
            "naive_top12_mean_overlap": float(O[np.ix_(naive_top12, naive_top12)].sum()
                                              / (PANEL_SIZE * (PANEL_SIZE - 1))),
            "alternatives": {name: [names[i] for i in idx] for name, idx in alternatives.items()},
            "alternatives_screened_idx": {name: idx for name, idx in alternatives.items()},
            "objective": {
                "alpha": ALPHA, "beta": BETA, "gamma": gamma,
                "num_reads": NUM_READS,
                "solver": "neal.SimulatedAnnealingSampler + 1-swap refinement",
                # Reported separately on purpose. raw_anneal is what the
                # annealer alone achieved; refined is after classical
                # postprocessing; greedy_reference is what a simple classical
                # heuristic reaches on the same objective. Lower is better.
                "raw_anneal": raw_obj,
                "refined": refined_obj,
                "greedy_reference": greedy_obj,
                "units": "rescaled: strength / max(s), overlap / p95(O)",
                "strength_scale": s_scale, "overlap_scale": o_scale,
            },
            "fitted_on": "training rows only",
            "seed": SEED,
        }
        write_json(PANELS_DIR / f"fold_{k}.json", payload)

        np.savez_compressed(
            PANELS_DIR / f"fold_{k}.npz",
            chosen=np.array(chosen), overlap=O, strength=s,
            frequency=freq, seed=SEED,
        )

        print(f"fold {k}: chose {len(chosen)} markers  "
              f"(mean shared-failure {payload['mean_pairwise_overlap']:.3f} "
              f"vs {payload['naive_top12_mean_overlap']:.3f} for naive top-12)")
        print(f"         objective: anneal {raw_obj:.2f} -> refined {refined_obj:.2f}  "
              f"(greedy reference {greedy_obj:.2f}; lower is better)")
        print(f"         stability over {STABILITY_SEEDS} seeds: "
              f"median {int(np.median(chosen_freq))}/{STABILITY_SEEDS}, "
              f"min {int(chosen_freq.min())}, max {int(chosen_freq.max())}")

        chosen_names_per_fold.append(set(payload["selected_names"]))
        per_fold.append({
            "fold": k,
            "selected_names": payload["selected_names"],
            "stability_median": int(np.median(chosen_freq)),
            "raw_anneal_objective": raw_obj,
            "refined_objective": refined_obj,
            "greedy_reference_objective": greedy_obj,
            "mean_pairwise_overlap": payload["mean_pairwise_overlap"],
            "naive_top12_mean_overlap": payload["naive_top12_mean_overlap"],
        })

    # Cross-fold agreement. Some movement is expected and correct -- each fold
    # selects from its own candidates using its own training rows. Identical
    # panels across all five folds would be suspicious, not reassuring.
    pairs = [len(a & b) for i, a in enumerate(chosen_names_per_fold)
             for b in chosen_names_per_fold[i + 1:]]
    print(f"\npanel agreement between folds: {min(pairs)}-{max(pairs)} of {PANEL_SIZE} markers shared")

    write_json(PANELS_DIR / "panel_summary.json", {
        "panel_size": PANEL_SIZE, "seed": SEED,
        "alpha": ALPHA, "beta": BETA, "num_reads": NUM_READS,
        "stability_seeds": STABILITY_SEEDS,
        "cross_fold_overlap_min": int(min(pairs)),
        "cross_fold_overlap_max": int(max(pairs)),
        "folds": per_fold,
    })
    print(f"OK: wrote {rel(PANELS_DIR)}/fold_*.json and fold_*.npz")


if __name__ == "__main__":
    main()
