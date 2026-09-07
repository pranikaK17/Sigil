# Early detection, answered with data

**Chain link 2.** The problem statement is about detecting disease early. Every
other document in this repo argues that our *approach* suits early detection —
a cheap panel, markers that fail differently, a system that knows when to shut
up. This one reports what happened when we actually measured it.

Two experiments. **They ship together**, and the reason is in
[PITCH.md](PITCH.md): the positive result is only believable because the null
shows what a result looks like when the age control fails.

> Numbers in this file are the registry's. Do not restate them elsewhere —
> reference this page or [PITCH.md](PITCH.md).
> Source: `artifacts/results/early_detection.json`, written by
> `ml/src/early_detection.py`. Screen: `/early`. Route: `GET /api/early`.

## Both are secondary, and neither is sealed

Neither analysis appears in `commitment/protocol.yaml`, and neither is in
`commitment_addendum/` either. Both were designed **after** the main comparison
had run, on a column the pipeline had never read. The payload says so in its
own `provenance` field, the API serves `sealed: false`, and the screen prints it
above the first result.

Running `early_detection.py` touches neither seal. Verified after every run:

```
venv/bin/python ml/src/seal.py --verify
venv/bin/python ml/src/seal.py --addendum --verify
```

What *is* reused, unchanged: the patient-disjoint fold manifest (the dataset
authors' own `strat_fold`), the cleaned and training-fitted feature matrices,
the 12-marker QUBO panels, and each fold's stored bandwidth `c`, `gamma` and
trained `theta`. Only the classifiers are refitted, on training rows only.

## 1 · Recent infarction vs chronic — positive

`infarction_stadium1` is the dataset authors' own staging of an infarction.
The pipeline has never touched it: not a feature, not a label, not a fold key.
So it is genuinely held out rather than recycled.

- Early = `{Stadium I, Stadium I-II, Stadium II}`
- Late = `{Stadium II-III, Stadium III}`
- **2,182 records from 1,967 patients** — 259 early, 1,923 late

| Model | Mean AUROC over 5 folds | Pooled 95% CI |
|---|---|---|
| `logistic_regression` | **0.7445** | [0.707, 0.771] |
| `rbf_svm` | 0.6459 | [0.611, 0.689] |
| `quantum_svm_trained` | 0.6443 | [0.606, 0.690] |
| `quantum_svm_fixed` | 0.6443 | [0.608, 0.688] |
| `age_only` | **0.4884** | [0.428, 0.503] |

**The quantum arm does not win here either, and plain logistic regression on
the same twelve markers beats both SVMs.** That is the same pattern as the main
comparison, where `pca12_rbf_svm` beats the quantum arm. Report it the same
way: the panel is what carries the result, not the kernel.

### The age control, which may never be cut

`age_only` scores **0.4884** — chance, with a CI that straddles 0.5 — and the
two groups have the **same median age, 69 against 68**. So this is not age
wearing a costume.

**PTB-XL's age column is not a plain number.** 293 records carry `age = 300`,
the dataset's sentinel for "older than 89". A raw mean over that column puts
the groups at 75.9 and 74.0 and would look like a real age gap. It is an
artefact of the sentinel. **Quote the medians.** The artifact also carries a
mean over the 89-and-under rows, so nobody has to compute it under pressure.

### What is excluded, and the sentence that follows from it

16,187 records have no staging recorded and 3,430 are recorded `unknown`. Both
are excluded — that is **90% of the dataset**.

> **Say:** "Among patients with a recorded infarction, we separate recent from
> chronic at 0.646, and that is not age — the groups are 69 and 68."
>
> **Never say:** "We detect heart attacks early in the population."

## 2 · Do we flag people before a cardiologist would? — a null

The question a clinician actually asks. Patients whose **first** ECG a
cardiologist called NORM, who have at least one later recording:

- **193 converters** (a later ECG is not NORM) vs **436 stable**
- median lead **24 days**; 54 converted more than six months later

Scored from the **stored** calibrated `P(abnormal)` on that first recording,
from the fold that held the patient out. Nothing is retrained, so it is
leakage-correct by construction.

| | AUROC |
|---|---|
| The platform (`quantum_svm_trained`) | 0.5643 [0.5151, 0.6128] |
| **Age alone** | **0.6754** |
| Age and the platform together | 0.6808 |

The platform's interval excludes 0.5, so on its own the number looks like a
finding. It is not. **Age alone does better.** Fitted together, the platform's
coefficient over age is **[−0.055, 0.298] — which includes zero.**

`verdict: "explained_by_age"` is written into the artifact so that no surface
can quote 0.5643 on its own.

> **Say:** "We tested whether we detect earlier than a clinician. On our data
> that signal was age. We report it as a null."
>
> **Never say:** "We detect disease earlier than a clinician."

## Why the null is not an appendix

A model that separates two groups at 0.56 with an interval excluding chance
looks like a result. Analysis B is that model, and it is worthless — the whole
effect is age. Analysis A is a stronger separation whose age control comes back
at chance.

Shipping A without B would be presenting the first kind of result while hiding
the evidence for how to tell them apart. `reporting_rule` in the artifact says
they ship together, and `/early` renders them on one screen at the same weight.

## Reproducing it

```
venv/bin/python ml/src/early_detection.py     # ~2 minutes; the quantum arm
                                              # projects 2,182 records x 5 folds
venv/bin/python -m pytest ml/tests/test_early_detection.py -q
```

Expect: five per-fold lines for analysis A, then the converter counts and the
verdict for analysis B, then `OK: wrote artifacts/results/early_detection.json`.

## Where this is stated

| Surface | What it carries |
|---|---|
| `artifacts/results/early_detection.json` | Everything, including `sealed: false` and `verdict` |
| `GET /api/early` | The artifact, unchanged, or `ready: false` |
| `/early` | Both results on one screen, the null at equal weight |
| [PITCH.md](PITCH.md) | The two registry rows and the say/never-say lines |
| [DEFENCE.md](DEFENCE.md) | The prepared answer to "so do you detect early?" |
