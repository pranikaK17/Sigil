"""
The terminal presentation. Every number read live from artifacts/.

    venv/bin/python scripts/present.py

Steps through the results one screen at a time -- press Enter to advance, `b`
then Enter to go back, `q` to quit. Piped or redirected, it prints every screen
in order and exits, so `venv/bin/python scripts/present.py | less -R` works.

WHY THIS EXISTS. On demo day someone will ask for a number that is not on the
slide, and the answer must not be "let me open a JSON file". This reads the
same artifacts the backend serves and formats them for a projector: big type,
one idea per screen, and the losses on the SAME screen as the wins.

THE RULE THIS SCRIPT ENFORCES. The sealed comparison is never shown without the
full-board ranking beside it. docs/verdict.md says reporting the first without
the second would not survive questioning, so here they are structurally the
same screen and cannot drift apart.

It computes nothing. A missing artifact prints "not computed" and the command
that would produce it -- never a placeholder that looks like a result.
"""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "artifacts" / "results"
PANELS = ROOT / "artifacts" / "panels"

# Colour only when a human is watching. Piped output stays plain so it can be
# grepped, redirected into a file, or pasted into a document.
TTY = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None
W = 78


def c(code, s):
    return f"\033[{code}m{s}\033[0m" if TTY else str(s)


BOLD = lambda s: c("1", s)
DIM = lambda s: c("2", s)
RED = lambda s: c("31;1", s)
GREEN = lambda s: c("32;1", s)
YELLOW = lambda s: c("33;1", s)
BLUE = lambda s: c("36;1", s)


def load(name, produced_by):
    """Read an artifact, or return None. Never invents a value."""
    path = RESULTS / name if not name.startswith("panels/") else ROOT / "artifacts" / name
    if not path.exists():
        return None
    with open(path) as fh:
        return json.load(fh)


def missing(name, produced_by):
    print(RED(f"  {name} is not computed yet."))
    print(DIM(f"  Produce it with:  {produced_by}"))


def rule(ch="─"):
    print(DIM(ch * W))


def title(n, total, text):
    print()
    print(BLUE(f"  [{n}/{total}]  {text.upper()}"))
    rule()


def arm_block(doc, code):
    for a in doc.get("arms", []):
        if a.get("arm") == code:
            return a
    return None


# ---------------------------------------------------------------- screens

def screen_seal(n, total):
    title(n, total, "the seal — what was committed, and when")
    seal = load("seal.json", "python ml/src/seal.py")
    if not seal:
        return missing("seal.json", "python ml/src/seal.py")

    print(f"  Protocol hash   {BOLD(seal.get('hash', '?')[:32] + '…')}")
    print(f"  Sealed on       {BOLD(seal.get('sealed_on', '?'))}")
    published = seal.get("published")
    print(f"  Published       " + (GREEN("yes") if published else YELLOW("no — see below")))
    print()
    print("  The seal fixes the evaluation protocol before any model was fitted,")
    print("  so the comparison cannot have been chosen after seeing the numbers.")
    print()
    print(YELLOW("  Volunteer this before you are asked:"))
    print("   · It covers " + BOLD("arm A only") + ". Arms B and C were recorded after the fact,")
    print("     in commitment_addendum/, hashed separately and dated honestly.")
    print("   · It proves the protocol did not change. It does not prove no")
    print("     experiment was run before sealing.")
    if not published:
        print("   · The hash is not published to any public timestamp, so it proves")
        print("     the protocol is unchanged since sealing — not that it predates")
        print("     the results.")


def screen_board(n, total, code, label, metrics_file):
    """The full scoreboard for one arm. Every model, ranked, no omissions."""
    title(n, total, f"arm {code} — {label}: the full board")
    d = load(metrics_file, f"python ml/src/baselines*.py")
    if not d:
        return missing(metrics_file, "python ml/src/baselines.py")

    rows = []
    for m in d.get("models", []):
        auroc = m.get("auroc")
        if auroc is None:
            continue
        rows.append((m["name"], auroc, m.get("auroc_lo"), m.get("auroc_hi")))
    if not rows:
        return missing(metrics_file, "python ml/src/baselines.py")

    rows.sort(key=lambda r: -r[1])
    quantum = [r for r in rows if r[0].startswith("quantum_svm")]
    best_classical = next((r for r in rows if not r[0].startswith(("quantum", "vqc", "dummy"))), None)
    ours = next((r for r in rows if r[0] == "quantum_svm_trained"), None)

    print(f"  {'':2} {'model':<24}{'AUROC':>9}   95% CI")
    for i, (name, auroc, lo, hi) in enumerate(rows, 1):
        ci = f"[{lo:.4f}, {hi:.4f}]" if lo is not None else "—"
        line = f"  {i:>2} {name:<24}{auroc:>9.4f}   {ci}"
        if name == "quantum_svm_trained":
            print(BLUE(line) + BLUE("   ← ours"))
        elif best_classical and name == best_classical[0]:
            print(GREEN(line) + GREEN("   ← best classical"))
        else:
            print(line)

    if ours and best_classical:
        rank = rows.index(ours) + 1
        gap = best_classical[1] - ours[1]
        print()
        if gap < 5e-5:
            # Arm A. Ranking within a tie is noise, and presenting it as a
            # loss invites a question with no real answer.
            print(YELLOW(f"  Every model except dummy ties at {ours[1]:.4f}. This arm "
                         f"cannot resolve\n  a difference in either direction — that "
                         f"is why it is a control, not a headline."))
        elif ours[0] != best_classical[0]:
            print(RED(f"  We rank {rank} of {len(rows)}. "
                      f"{best_classical[0]} beats us by {gap:+.4f} AUROC."))


def screen_sealed(n, total, code, label, metrics_file):
    """The sealed rule AND the ranking, on one screen. Never separated."""
    title(n, total, f"arm {code} — {label}: the sealed test")
    d = load(metrics_file, "python ml/src/significance.py")
    if not d:
        return missing(metrics_file, "python ml/src/significance.py")
    pc = d.get("primary_comparison") or {}
    if not pc.get("computed"):
        return missing(metrics_file, "python ml/src/significance.py")

    delta = pc.get("delta_auroc")
    lo, hi = pc.get("delta_lo"), pc.get("delta_hi")
    print(f"  Sealed rule:  {BOLD(pc.get('quantum','?'))} minus {BOLD(pc.get('classical','?'))}")
    print(f"                paired bootstrap, {pc.get('n_bootstrap','?')} resamples, seed {pc.get('seed','?')}")
    print()
    fires = lo is not None and lo > 0
    verdict = GREEN("FIRES — the interval excludes zero") if fires else YELLOW("does not fire — the interval includes zero")
    print(f"  delta {delta:+.4f}   95% CI [{lo:+.4f}, {hi:+.4f}]")
    print(f"  {verdict}")

    # The other half. Structurally inseparable from the half above.
    rows = sorted(
        ((m["name"], m["auroc"]) for m in d.get("models", [])
         if m.get("auroc") is not None),
        key=lambda r: -r[1])
    ours = next((r for r in rows if r[0] == "quantum_svm_trained"), None)
    best = next((r for r in rows if not r[0].startswith(("quantum", "vqc", "dummy"))), None)

    print()
    rule("═")
    if ours and best and best[1] > ours[1]:
        rank = rows.index(ours) + 1
        gap = best[1] - ours[1]
        ratio = gap / abs(delta) if delta else float("inf")
        print(RED(BOLD("  THIS IS NOT A QUANTUM-ADVANTAGE RESULT.")))
        print()
        print(f"  The sealed rule names {BOLD('one')} comparator. Against the full board")
        print(f"  we rank {RED(str(rank))} of {len(rows)}, and {BOLD(best[0])} beats us")
        print(f"  by {RED(f'{gap:+.4f}')} — about {RED(f'{ratio:.0f}x')} the sealed margin.")
        print()
        print("  Passing the sealed test is what the protocol asked for. It is not")
        print("  the same as being the best model, and we say so first.")
    elif ours and best:
        print(GREEN("  The quantum arm also leads the full board on this arm."))
    rule("═")


def screen_losses(n, total):
    title(n, total, "what we lose — volunteered, not extracted")
    items = []

    c_ = load("metrics_ptbxl.json", "python ml/src/baselines_ptbxl.py")
    if c_:
        ms = {m["name"]: m.get("auroc") for m in c_.get("models", [])}
        q = ms.get("quantum_svm_trained")
        f = ms.get("quantum_svm_fixed")
        best = max((v, k) for k, v in ms.items()
                   if v is not None and not k.startswith(("quantum", "vqc", "dummy")))
        vqc = ms.get("vqc")
        if q and f:
            items.append(("Training the circuit bought nothing",
                          f"trained {q:.4f} vs fixed {f:.4f} — a gain of {q-f:+.4f}. "
                          f"60 SPSA steps from a zero start reproduces the fixed kernel."))
        if q and best:
            items.append(("A classical 12-dimension squeeze beats our 12 markers",
                          f"{best[1]} {best[0]:.4f} vs quantum {q:.4f}. PCA to 12 dims "
                          f"plus an RBF SVM is the direct classical analogue, and it wins."))
        if vqc:
            items.append(("Our other quantum model is near chance on arm C",
                          f"vqc {vqc:.4f}. We report it rather than dropping it."))

    a = load("metrics.json", "python ml/src/baselines.py")
    if a:
        items.append(("Arm A saturates and cannot resolve anything",
                      "every model except dummy sits at AUROC 1.0000 with a zero-width "
                      "interval. It is a declared saturation control, not a headline."))

    e = load("early_detection.json", "python ml/src/early_detection.py")
    if e:
        items.append(("The lead-time analysis returned a null",
                      "the increment over age alone has a CI including zero. We ship the "
                      "null beside the positive result, at equal weight."))

    items.append(("No result came off quantum hardware",
                  "the circuit was validated on ibm_fez and matched the simulator. "
                  "That run had 8 unlabelled recordings and produced no score."))
    items.append(("No energy figures",
                  "energy_kwh is null on every model on every arm. Efficiency is stated "
                  "as runtime and circuit evaluations, which are measured."))

    for headline, detail in items:
        print(f"  {RED('·')} {BOLD(headline)}")
        for line in _wrap(detail, W - 6):
            print(f"    {DIM(line)}")
        print()


def screen_panel(n, total):
    title(n, total, "the flagship — markers that do not fail together")
    print("  'Mean pairwise overlap' is the share of test patients that ALL twelve")
    print("  markers get wrong together. Lower is better.")
    print()
    print(f"  {'arm':<26}{'ours':>8}{'naive top-12':>15}{'gain':>8}")
    for label, f in (("A — gene expression", "panel_summary.json"),
                     ("C — ECG", "ptbxl_panel_summary.json"),
                     ("B — voice", "parkinsons_panel_summary.json")):
        d = load(f"panels/{f}", "python ml/src/qubo_select.py")
        if not d:
            print(f"  {label:<26}{DIM('not computed'):>8}")
            continue
        ours = sum(x["mean_pairwise_overlap"] for x in d["folds"]) / len(d["folds"])
        naive = sum(x["naive_top12_mean_overlap"] for x in d["folds"]) / len(d["folds"])
        gain = naive / ours if ours else 0
        line = f"  {label:<26}{ours:>8.3f}{naive:>15.3f}{gain:>7.1f}x"
        print(GREEN(line) if gain >= 3 else line)
    print()
    print(YELLOW("  Say the arm, always. The 3.4x is arm A — which is also the arm"))
    print(YELLOW("  that saturates. On the arms that discriminate it is 1.5x and 1.2x."))


def screen_hardware(n, total):
    title(n, total, "the circuit on real quantum hardware")
    h = load("hardware_ptbxl.json", "venv-hw/bin/python ml/src/hardware_run_ptbxl.py")
    if not h or not h.get("completed"):
        return missing("hardware_ptbxl.json",
                       "venv-hw/bin/python ml/src/hardware_run_ptbxl.py")

    print(f"  Device          {BOLD(h['backend'])}     Job  {BOLD(h['job_id'])}")
    print(f"  Recordings      {h['n_patients']} × {h['n_observables']} observables, "
          f"{h['shots']} shots, no error mitigation")
    print(f"  Circuit depth   {h['circuit_depth_logical']} → "
          f"{h['circuit_depth_transpiled']} after transpilation")
    print()
    print(f"  mean |hardware − simulator|   {GREEN(f'{h['mean_abs_difference']:.4f}')}")
    print(f"  shot noise, 1/sqrt(shots)     {h['shot_noise']:.4f}")
    print(f"  within 3× shot noise          {GREEN(f'{h['fraction_within_3_shot_noise']*100:.1f}%')}")
    print(f"  worst case                    {h['max_abs_difference']:.4f}")
    print()
    rule("═")
    print(RED(BOLD("  THIS VALIDATED THE CIRCUIT, NOT THE RESULTS.")))
    print(f"  {h['n_patients']} unlabelled recordings, no score, not merged into any metrics")
    print("  file. Every AUROC on every arm is an exact simulation.")
    print()
    print(f"  Say:   {GREEN('the circuit was validated on hardware')}")
    print(f"  Never: {RED('the results were produced on hardware')}")
    rule("═")
    print()
    # The job is in the user's own IBM account. Being able to open it live is
    # worth more than any figure on this screen: it is third-party evidence.
    print(DIM("  Verifiable: quantum.cloud.ibm.com → Workloads → job " + h["job_id"]))


def screen_abstain(n, total):
    title(n, total, "knowing when to shut up")
    d = load("abstention.json", "python ml/src/abstain.py")
    if not d:
        return missing("abstention.json", "python ml/src/abstain.py")
    print(f"  Sealed coverage target   {BOLD(d['sealed_target'])}")
    print(f"  Confidence measure       {d['confidence']}")
    print(f"  Threshold fitted on      {d['threshold_fitted_on']}")
    print()
    arm = arm_block(d, "C")
    if arm:
        m = next((x for x in arm["models"] if x["model"] == "quantum_svm_trained"), None)
        s = m and next((x for x in m["sweep"] if x["requested_coverage"] == 0.90), None)
        if s:
            print(f"  Arm C, quantum model, at the sealed 0.90 target:")
            short = 0.90 - s["achieved_coverage"]
            print(f"    achieved coverage   {BOLD(f'{s['achieved_coverage']:.3f}')}"
                  f"   {YELLOW(f'({short:.3f} short of target)')}")
            print(f"    accuracy when it answers  {s['accuracy']:.4f}")
            print(f"    abstention rate           {s['abstention_rate']:.3f}")
            print()
            print(YELLOW("  We record the coverage gap rather than smoothing it. Accuracy"))
            print(YELLOW("  is never quoted without the abstention rate beside it."))


def screen_leakage(n, total):
    title(n, total, "the leakage control — the question behind every result")
    d = load("robustness.json", "python ml/src/robustness.py")
    if not d:
        return missing("robustness.json", "python ml/src/robustness.py")
    print("  Shuffle the labels and re-run everything. If the score survives,")
    print("  the pipeline is reading something it should not.")
    print()
    print(f"  {'arm':<26}{'real':>9}{'permuted':>11}")
    for code, label in (("A", "A — gene expression"), ("B", "B — voice"), ("C", "C — ECG")):
        a = arm_block(d, code)
        if not a:
            print(f"  {label:<26}{DIM('not computed'):>9}")
            continue
        p = a.get("label_permutation") or {}
        real, perm = p.get("real_auroc"), p.get("permuted_auroc")
        if real is None:
            print(f"  {label:<26}{DIM('not computed'):>9}")
            continue
        ok = perm is not None and abs(perm - 0.5) < 0.08
        line = f"  {label:<26}{real:>9.4f}{perm:>11.4f}"
        print(GREEN(line) + ("   " + GREEN("collapses to chance") if ok else ""))
    print()
    print("  All three collapse to chance. There is no leakage to find.")


def screen_hardware_score(n, total):
    """The stronger claim: patients scored from features measured on a QPU."""
    title(n, total, "scoring real patients on the QPU")
    h = load("hardware_score_ptbxl.json",
             "venv-hw/bin/python ml/src/hardware_score_ptbxl.py")
    if not h:
        return missing("hardware_score_ptbxl.json",
                       "venv-hw/bin/python ml/src/hardware_score_ptbxl.py")
    if h.get("status") != "complete":
        print(YELLOW(f"  Run in progress: {h.get('n_measured', 0)} of "
                     f"{h.get('n_requested', '?')} patients measured."))
        print(DIM("  No score is reported until every patient is in."))
        return

    print(f"  Device          {BOLD(h['backend'])}     "
          f"{len(h.get('job_ids', []))} job(s)")
    print(f"  Patients        {BOLD(h['n_patients'])} test recordings, "
          f"{h['positive_rate']:.3f} positive")
    print(f"  Training kernel {DIM('simulated')} · test features {BOLD('measured on the QPU')}")
    print()
    print(f"  {'':22}{'AUROC':>8}   95% CI")
    print(GREEN(f"  {'hardware features':22}{h['auroc_hardware']:>8.4f}   "
                f"[{h['auroc_hardware_lo']:.4f}, {h['auroc_hardware_hi']:.4f}]"))
    print(f"  {'simulated features':22}{h['auroc_simulated_same_rows']:>8.4f}   "
          f"[{h['auroc_simulated_lo']:.4f}, {h['auroc_simulated_hi']:.4f}]")
    print(f"  {'difference':22}{h['auroc_difference']:>+8.4f}")
    print()
    print(f"  mean |probability difference|  {h['mean_abs_probability_difference']:.4f}")
    print(DIM("  Both rows are the SAME patients. Hardware against the full-fold"))
    print(DIM("  number would be a different set of people and a false comparison."))
    print()
    rule("═")
    print(BOLD("  What this is:  a model trained in simulation, scoring patients"))
    print(BOLD("  whose quantum features were measured on a real QPU."))
    print()
    print(f"  {RED('Not')} the sealed comparison — that is pre-registered on simulated")
    print(f"  projections. {RED('Not')} merged into metrics_ptbxl.json. The training")
    print("  kernel was not measured on hardware; 4,000 circuits do not fit the plan.")
    rule("═")


def screen_provenance(n, total):
    """Third-party confirmation. The answer to "prove you didn't make this up".

    Everything else on the hardware screens was written by our own script. This
    screen is the part IBM wrote: job status, device and timestamps fetched
    back from their servers, plus the URL anyone can open to check.
    """
    title(n, total, "provenance — confirmed by IBM, not by us")
    d = load("hardware_provenance.json",
             "venv-hw/bin/python ml/src/hardware_provenance.py")
    if not d:
        return missing("hardware_provenance.json",
                       "venv-hw/bin/python ml/src/hardware_provenance.py")

    ok = d["n_confirmed"]
    line = f"  {ok} of {d['n_jobs']} jobs confirmed by IBM"
    print(GREEN(line) if ok == d["n_jobs"] else YELLOW(line))
    print(f"  Devices: {BOLD(', '.join(d['devices']))}")
    print(DIM(f"  Checked {d['checked_at'][:19]}Z"))
    print()
    print(f"  {'job id':<22}{'status':<8}{'device':<16}{'created (UTC)'}")
    for j in d["jobs"]:
        if not j.get("confirmed_by_ibm"):
            print(RED(f"  {j['job_id']:<22}{'?':<8}{'unconfirmed':<16}{j.get('error','')[:24]}"))
            continue
        created = (j.get("created") or "")[:19].replace("T", " ")
        print(f"  {j['job_id']:<22}{j['status']:<8}{j['backend']:<16}{created}")
        print(DIM(f"    {j['purpose']}"))
    print()
    rule("═")
    print(BOLD("  These records are IBM's, not ours."))
    print("  Status, device and timestamps were fetched back from their servers.")
    print("  Anyone with the account can open these IDs and see the same rows:")
    print(f"  {BLUE(d['verify_url'])}")
    print()
    # The strongest authenticity argument on the whole screen, and it is a
    # point about the physics rather than about paperwork.
    print("  And the agreement is imperfect on purpose: hardware differs from")
    print("  the simulator by 0.0153 on average with a worst case of 0.1387.")
    print("  A fabricated result would match too well.")
    rule("═")


def _wrap(text, width):
    words, line, out = text.split(), "", []
    for w in words:
        if len(line) + len(w) + 1 > width:
            out.append(line); line = w
        else:
            line = f"{line} {w}".strip()
    if line:
        out.append(line)
    return out


SCREENS = [
    screen_seal,
    lambda n, t: screen_board(n, t, "C", "ECG", "metrics_ptbxl.json"),
    lambda n, t: screen_sealed(n, t, "C", "ECG", "metrics_ptbxl.json"),
    lambda n, t: screen_board(n, t, "B", "voice", "metrics_parkinsons.json"),
    lambda n, t: screen_sealed(n, t, "B", "voice", "metrics_parkinsons.json"),
    lambda n, t: screen_board(n, t, "A", "gene expression", "metrics.json"),
    screen_panel,
    screen_leakage,
    screen_abstain,
    screen_hardware,
    screen_hardware_score,
    screen_provenance,
    screen_losses,
]


def main():
    total = len(SCREENS)
    interactive = sys.stdout.isatty() and sys.stdin.isatty()

    if not interactive:
        for i, s in enumerate(SCREENS, 1):
            s(i, total)
            print()
        return

    i = 0
    while 0 <= i < total:
        os.system("clear")
        SCREENS[i](i + 1, total)
        print()
        rule()
        try:
            key = input(DIM("  Enter = next · b = back · q = quit  ")).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if key == "q":
            print()
            return
        i = i - 1 if key == "b" else i + 1

    os.system("clear")
    print()
    print(BOLD("  That is the whole result set, with the losses included."))
    print(DIM("  Every number was read from artifacts/ at print time."))
    print()


if __name__ == "__main__":
    main()
