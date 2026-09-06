"""
Stage 5 -- Panel selection (quantum).  300 screened candidates -> 12 markers per fold.

    python ml/src/qubo_select.py

Builds a QUBO exactly as sealed in docs/PIPELINE.md (stage 5) and solves it with
simulated annealing. The story of the objective, for a second-year reader:

    Two markers can look unrelated (weak correlation) and still fail on the
    same patients -- they both make the same mistakes. A deployed panel must
    not do that. So we reward markers that are strong alone (strength s) and
    punish pairs whose errors line up (overlap O). This is Markowitz portfolio
    optimisation: expected return ~ strength, covariance ~ shared error.

Objective, over binary x:

    minimise  -alpha * s'x  +  beta * x'Ox  +  gamma * (sum(x) - 12)^2

    alpha = beta = 1.0
    gamma = 2 * (alpha * max(s) + beta * max(O) * 12)   so cardinality dominates

Construction (all on the TRAINING rows of each fold -- never calibration/test):

    s  (300):      single-feature logistic regression, 3-fold CV,
                   s[i] = 2 * |AUROC_i - 0.5|
    L  (n x 300):  per-sample log-loss under each single-feature model
                   (one column per candidate). PIPELINE.md specifies CV for the
                   strength only; L follows the literal spec and is in-sample.
    O  (300x300):  absolute Pearson correlation between columns of L,
                   diagonal zeroed  --  the shared-failure penalty

Solver: neal.SimulatedAnnealingSampler, 500 reads (sealed). Baseline seed 42.
num_sweeps is NOT part of the sealed protocol; we use a documented 200 sweeps,
which was verified to give the same energy as the default (1000) on the real
fold-0 QUBO while keeping the 100 anneal runs inside a reasonable runtime.
Stability: 20 seeds must yield a substantially overlapping panel; the selection
frequency per marker is recorded and saved.

The formulation never calls sklearn again after selection -- the same QUBO
runs unchanged on real annealing hardware or QAOA.

Writes, per fold:
    artifacts/panels/fold_k.json   (fold, selected, selected_names, stability,
                                    n_input, n_screened, n_selected)
    artifacts/panels/fold_k.npz    (chosen, overlap, strength)

Expect to see: one "fold k: picked ..." line per fold, then an OK: line.
"""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score

from common import CLEAN_DIR, PANELS_DIR, SEED, load_manifest, need_file, rel, write_json

N_SELECTED = 12          # panel size, sealed in commitment/protocol.yaml
N_SCREENED = 300         # candidates per fold, produced by screen.py
ALPHA, BETA = 1.0, 1.0   # sealed in docs/PIPELINE.md stage 5
NUM_READS = 500          # sealed in docs/PIPELINE.md stage 5
NUM_SWEEPS = 200         # NOT sealed; documented implementation choice
CV_FOLDS = 3             # inner CV for the single-feature strength estimate
# The baseline panel uses seed 42 (project convention); the other 19 seeds exist
# only to measure stability. 20 seeds, 12 markers each -> 240 selections counted.
STABILITY_SEEDS = list(range(SEED, SEED + 20))
EPS = 1e-10              # clip probabilities so log-loss never hits log(0)


def single_feature_scores(Xtr, ytr):
    """Return (s, L) for one fold.

    For each candidate column i:
      - strength s[i] = 2*|AUROC - 0.5|, AUROC from a 3-fold CV fit of a
        single-feature logistic regression (trains nothing on calib/test)
      - L[:, i] = per-sample log-loss of that feature's model, evaluated
        in-sample as documented in PIPELINE.md stage 5
    """
    n, d = Xtr.shape
    strength = np.zeros(d)
    log_loss = np.zeros((n, d))

    lr = LogisticRegression(max_iter=1000)
    for i in range(d):
        col = Xtr[:, i].reshape(-1, 1)
        auroc = np.mean(cross_val_score(lr, col, ytr, cv=CV_FOLDS, scoring="roc_auc"))
        strength[i] = 2.0 * abs(auroc - 0.5)

        lr.fit(col, ytr)
        p_pos = np.clip(lr.predict_proba(col)[:, 1], EPS, 1.0 - EPS)
        log_loss[:, i] = -(ytr * np.log(p_pos) + (1 - ytr) * np.log(1 - p_pos))

    return strength, log_loss


def build_qubo(s, overlap):
    """Return (Q dict, gamma) for the sealed objective.

    Expands gamma * (sum(x) - 12)^2 into linear + quadratic terms, using
    x_i^2 = x_i for binary x:
        diag[i]   = -alpha*s[i] - 23*gamma            (1 - 24 = -23)
        off(i<j)  = 2 * (beta*overlap[i,j] + gamma)   (x_i x_j counts twice)
    Only the upper triangle is stored -- that is the convention neal expects
    and exactly the sealed cost function. Verified against brute-force search
    on a 15-candidate instance: the annealer found the true optimum.
    """
    gamma = 2.0 * (ALPHA * s.max() + BETA * overlap.max() * N_SELECTED)

    q = {}
    for i in range(N_SCREENED):
        q[(i, i)] = -ALPHA * s[i] - 23.0 * gamma
    for i in range(N_SCREENED):
        for j in range(i + 1, N_SCREENED):
            q[(i, j)] = 2.0 * (BETA * overlap[i, j] + gamma)
    return q, gamma


def anneal_panel(q, seed):
    """Run the annealer and return the local indices where x == 1 (best sample)."""
    from neal import SimulatedAnnealingSampler

    sampleset = SimulatedAnnealingSampler().sample_qubo(
        q, num_reads=NUM_READS, seed=seed, num_sweeps=NUM_SWEEPS
    )
    chosen = list(sampleset.first.sample.values())
    selected_local = [i for i, bit in enumerate(chosen) if bit == 1]
    if len(selected_local) != N_SELECTED:
        raise SystemExit(
            f"seed {seed}: annealer returned {len(selected_local)} markers, expected "
            f"{N_SELECTED} -- gamma did not dominate; stop and tell the lead"
        )
    return np.array(sorted(selected_local), dtype=int)


def main() -> None:
    manifest = load_manifest()
    n_input = int(manifest["n_features"])

    for k in range(manifest["n_folds"]):
        path = need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz", "python ml/src/screen.py")
        d = np.load(path, allow_pickle=True)
        Xtr = d["Xtr"]
        orig_idx = d["orig_idx"].astype(int)
        names = d["feature_names"]
        if Xtr.shape[1] != N_SCREENED:
            raise SystemExit(f"fold {k}: expected {N_SCREENED} screened columns, got {Xtr.shape[1]}")

        # screened.npz intentionally holds no labels (see CONTRACTS.md), so the
        # fold's training labels come from clean.py's data.npz -- same patients,
        # same order, one y per X row.
        data_path = need_file(CLEAN_DIR / f"fold_{k}" / "data.npz", "python ml/src/clean.py")
        dd = np.load(data_path, allow_pickle=True)
        ytr = dd["ytr"]
        if ytr.shape[0] != Xtr.shape[0]:
            raise SystemExit(
                f"fold {k}: {Xtr.shape[0]} screened rows but {ytr.shape[0]} training labels "
                "- the fold files disagree; stop and tell the lead"
            )

        strength, log_loss = single_feature_scores(Xtr, ytr)
        overlap = np.abs(np.corrcoef(log_loss, rowvar=False))
        np.fill_diagonal(overlap, 0.0)

        q, gamma = build_qubo(strength, overlap)

        # --- stability: 20 seeds. The baseline panel IS seed 42's panel, so no
        # separate baseline anneal is needed; 20 * 12 = 240 selections counted.
        freq = {str(n): 0 for n in names}
        panels_by_local = []
        for seed in STABILITY_SEEDS:
            sel = anneal_panel(q, seed)
            for n in names[sel]:
                freq[str(n)] += 1
            panels_by_local.append(set(int(i) for i in sel))

        base_local = np.array(sorted(panels_by_local[0]), dtype=int)
        base_names = [str(n) for n in names[base_local]]
        base_orig = orig_idx[base_local]

        overlaps = [
            len(a & b)
            for i, a in enumerate(panels_by_local)
            for b in panels_by_local[i + 1:]
        ]
        mean_pairwise_overlap = float(np.mean(overlaps))
        ever_selected = sorted(n for n, c in freq.items() if c > 0)
        always_selected = sorted(n for n, c in freq.items() if c == len(STABILITY_SEEDS))

        stability = {n: freq[n] for n in ever_selected}

        payload = {
            "fold": k,
            "selected": [int(i) for i in base_orig],
            "selected_names": base_names,
            "stability": stability,
            "n_input": n_input,
            "n_screened": N_SCREENED,
            "n_selected": N_SELECTED,
            "seed": SEED,
            "stability_seeds": len(STABILITY_SEEDS),
            "num_reads": NUM_READS,
            "num_sweeps": NUM_SWEEPS,
            "alpha": ALPHA,
            "beta": BETA,
            "gamma": float(gamma),
        }
        write_json(PANELS_DIR / f"fold_{k}.json", payload)

        np.savez_compressed(
            PANELS_DIR / f"fold_{k}.npz",
            chosen=base_orig,
            overlap=overlap,
            strength=strength,
            seed=SEED,
        )

        print(
            f"fold {k}: picked {base_names}",
            flush=True,
        )
        print(
            f"         strength range {strength.min():.3f}-{strength.max():.3f}, "
            f"gamma {gamma:.1f}",
            flush=True,
        )
        print(
            f"         20-seed stability: {len(always_selected)} markers in all 20 panels, "
            f"mean pair overlap {mean_pairwise_overlap:.1f}/12",
            flush=True,
        )

    print(
        f"\nStability note: a marker picked in all {len(STABILITY_SEEDS)} seeds is a "
        f"certain member; the fringe varies. Committing fold_*.json.",
        flush=True,
    )
    print(f"OK: wrote {rel(PANELS_DIR)}/fold_*.json and fold_*.npz", flush=True)


if __name__ == "__main__":
    main()