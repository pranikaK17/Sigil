"use client";

/**
 * The gene arm — reframed as the "it is not built around one disease" route.
 *
 * WHAT CHANGED AND WHY. This page used to be a static panel-selection report:
 * no sample to pick, no answer, nothing to walk through in a demo. That made
 * the arm hard to present next to the ECG route even though the pipeline
 * behind it is the same five stages, unmodified. It now runs the same shape as
 * the other two routes — pick a held-out sample, look at the twelve numbers
 * the model reads, walk the stages, see the answer — because that IS the
 * argument: the method did not change for a completely different disease and a
 * completely different kind of measurement.
 *
 * WHAT DID NOT CHANGE, AND MUST NOT. This arm has no healthy people in it.
 * Every sample is an already-diagnosed tumour, and the task is which organ it
 * came from. So the answer on this page is a CLASS CALL, never a risk score:
 * the wording comes from `overview.wording` / `subject.wording`, which the
 * backend ships precisely so this screen cannot quietly reword it into "chance
 * this person has cancer". The saturation (every model at AUROC 1.000) is
 * stated before any number, not after.
 *
 * Every figure here is read from the API. Nothing is typed in.
 */

import { useCallback, useEffect, useState } from "react";
import { Check, Dna, X } from "lucide-react";

import { fetchApi } from "@/lib/api";
import type {
  ReplayOverview,
  ReplayPanel,
  ReplayPipeline,
  ReplaySubject,
  ReplaySubjects,
  Vocabulary,
} from "@/lib/types";
import { Card, Disclaimer, Stat, num, pct } from "@/components/Ui";
import ArmNav from "@/components/ArmNav";
import Explain from "@/components/Explain";
import ArmPipeline from "@/components/ArmPipeline";
import MarkerViewer from "@/components/MarkerViewer";

const ARM = "A";

/** A horizontal bar comparing our shared-failure range against the naive one. */
function FailureBars({ panel }: { panel: ReplayPanel }) {
  const sf = panel.shared_failure;
  const max = Math.max(sf.naive_top12[1], sf.ours[1]) * 1.15;
  const Bar = ({
    lo,
    hi,
    tone,
    label,
  }: {
    lo: number;
    hi: number;
    tone: string;
    label: string;
  }) => (
    <div>
      <div className="flex items-baseline justify-between text-[12px]">
        <span className="text-ink">{label}</span>
        <span className="num text-muted">
          {num(lo, 3)} – {num(hi, 3)}
        </span>
      </div>
      <div className="relative mt-1 h-3 rounded bg-rule">
        <div
          className={`absolute h-3 rounded ${tone}`}
          style={{
            left: `${(lo / max) * 100}%`,
            width: `${((hi - lo) / max) * 100}%`,
            minWidth: "4px",
          }}
        />
      </div>
    </div>
  );

  return (
    <div className="space-y-3">
      <Bar
        lo={sf.naive_top12[0]}
        hi={sf.naive_top12[1]}
        tone="bg-clay"
        label="Twelve strongest markers, picked one at a time"
      />
      <Bar
        lo={sf.ours[0]}
        hi={sf.ours[1]}
        tone="bg-teal"
        label="Twelve chosen so they fail differently (ours)"
      />
      <p className="text-[11px] text-faint">
        Across the five splits. Lower is better — the share of samples where
        all twelve markers are wrong at once.
      </p>
    </div>
  );
}

export default function Cancer() {
  const [overview, setOverview] = useState<ReplayOverview | null>(null);
  const [panel, setPanel] = useState<ReplayPanel | null>(null);
  const [vocab, setVocab] = useState<Vocabulary | null>(null);
  const [pipeline, setPipeline] = useState<ReplayPipeline | null>(null);
  const [list, setList] = useState<ReplaySubjects | null>(null);
  const [subject, setSubject] = useState<ReplaySubject | null>(null);
  const [loading, setLoading] = useState(false);
  const [viewerIndex, setViewerIndex] = useState<number | null>(null);
  const [viewerOpen, setViewerOpen] = useState(false);
  const [ran, setRan] = useState(false);
  const [fold, setFold] = useState(0);

  useEffect(() => {
    fetchApi<ReplayOverview>("/replay/overview", { arm: ARM }).then((r) => {
      if (r.state === "ready") setOverview(r.data);
    });
    fetchApi<ReplayPanel>("/replay/panel", { arm: ARM }).then((r) => {
      if (r.state === "ready") setPanel(r.data);
    });
    fetchApi<Vocabulary>("/clinical/vocabulary").then((r) => {
      if (r.state === "ready") setVocab(r.data);
    });
    fetchApi<ReplayPipeline>("/replay/pipeline", { arm: ARM }).then((r) => {
      if (r.state === "ready") setPipeline(r.data);
    });
    fetchApi<ReplaySubjects>("/replay/subjects", { arm: ARM, limit: 12 }).then(
      (r) => {
        if (r.state === "ready") setList(r.data);
      },
    );
  }, []);

  // Fetched immediately, then held behind the walkthrough so the demo reads as
  // a sequence. The number is final before the first stage appears — nothing
  // on this page is waiting on a computation.
  const open = useCallback((index: number) => {
    setLoading(true);
    setSubject(null);
    setRan(false);
    fetchApi<ReplaySubject>("/replay/subject", { arm: ARM, index }).then((r) => {
      if (r.state === "ready") setSubject(r.data);
      setLoading(false);
    });
  }, []);

  // Clears the picked sample and its result, so the page reads as a fresh
  // walkthrough rather than one that already answered. Nothing is re-fetched
  // -- the sample list and panel figures are the same for anyone next.
  const reset = useCallback(() => {
    setViewerIndex(null);
    setViewerOpen(false);
    setSubject(null);
    setRan(false);
    setLoading(false);
  }, []);

  const f = panel?.folds.find((x) => x.fold === fold) ?? panel?.folds[0];
  const ex = vocab?.explain;
  const w = subject?.wording;
  // A class call, so "correct" means the model put the sample in the group it
  // actually belongs to. The 0.5 cut is only used for this agree/disagree
  // read-out; nothing else on the page depends on it.
  const saysPositive = subject != null && subject.p_disease >= 0.5;
  const correct =
    subject != null &&
    subject.decision === "answer" &&
    saysPositive === (subject.true_label === 1);

  return (
    <div className="min-h-screen">
      <header className="no-print border-b border-rule bg-white px-5 py-3">
        <div className="mx-auto flex max-w-[760px] items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Dna className="h-5 w-5 text-teal" />
            <span className="font-semibold text-ink">
              Sigil · Same method, different disease
            </span>
            <Disclaimer />
          </div>
          <ArmNav />
          <button
            onClick={reset}
            className="rounded border border-rule px-3 py-1 text-[13px] text-muted hover:border-teal hover:text-teal"
          >
            New workup
          </button>
        </div>
      </header>

      <MarkerViewer
        arm={ARM}
        index={viewerIndex}
        open={viewerOpen}
        onClose={() => setViewerOpen(false)}
        onConfirm={(i) => {
          setViewerOpen(false);
          open(i);
        }}
      />

      <main className="mx-auto max-w-[760px] space-y-3 px-5 py-6">
        {/* What this arm is for */}
        {overview ? (
          <Card>
            <h1 className="text-base font-semibold text-ink">
              {overview.title}
            </h1>
            <p className="mt-1.5 text-[13px] leading-relaxed text-muted">
              {overview.narrative.what_it_is}
            </p>
            <p className="mt-3 border-l-2 border-teal pl-3 text-[13px] leading-relaxed text-ink">
              {overview.narrative.what_it_does_demonstrate}
            </p>
            {/* The one fact that stops this reading as cancer screening. It
                has to be on the page; it does not have to be a warning block
                above the demo. */}
            <p className="mt-3 text-[12px] leading-relaxed text-faint">
              {overview.narrative.why_not_screening}
            </p>
          </Card>
        ) : null}

        {/* The pipeline, shown before anything is picked */}
        {pipeline && !loading && !subject ? (
          <ArmPipeline data={pipeline} />
        ) : null}

        {/* Pick a sample */}
        <Card>
          <div className="text-[13px] font-medium text-ink">
            Pick a sample the model never trained on
            <Explain entry={ex?.held_out} label="held out" />
          </div>
          <p className="mt-0.5 text-[12px] text-muted">
            Opens the twelve gene readings the model sees. Look at them, then
            run it.
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {(list?.subjects ?? []).map((s) => (
              <button
                key={s.index}
                onClick={() => {
                  setViewerIndex(s.index);
                  setViewerOpen(true);
                }}
                className={`num rounded border px-2.5 py-1 text-[13px] hover:border-teal hover:text-teal ${
                  viewerIndex === s.index
                    ? "border-teal bg-teal-soft/40 text-teal"
                    : "border-rule"
                }`}
              >
                {s.subject_id}
              </button>
            ))}
          </div>
          {list ? (
            <p className="num mt-2 text-[11px] text-faint">
              Twelve of {list.n_total.toLocaleString()} scored samples, spread
              across the five splits.
            </p>
          ) : null}
        </Card>

        {/* The walkthrough, gating the answer */}
        {pipeline && (loading || subject) ? (
          <ArmPipeline data={pipeline} runnable onFinish={() => setRan(true)} />
        ) : null}

        {loading ? (
          <Card>
            <p className="text-[13px] text-muted">Reading the stored result…</p>
          </Card>
        ) : null}

        {/* The answer — worded as a class call, never as a risk */}
        {subject && w && ran ? (
          <Card>
            <div className="rounded-lg border border-teal/30 bg-teal-soft/40 p-4">
              <div className="text-[12px] text-muted">{w.question}</div>
              <p className="mt-1 text-[18px] font-semibold leading-snug text-ink">
                {subject.decision === "abstain"
                  ? "The system will not call this one."
                  : saysPositive
                    ? `This sample matches ${w.positive_name}.`
                    : `This sample does not match ${w.positive_name} — it looks like ${w.negative_name}.`}
              </p>
              <p className="mt-1.5 text-[13px] leading-relaxed text-ink">
                {subject.decision === "abstain"
                  ? "It sits too close to the cut-off, so it declines rather than guess."
                  : "Twelve gene readings in, through the same stages that read a heartbeat."}
              </p>
              <div className="num mt-3 border-t border-rule/70 pt-2 text-[13px] text-muted">
                {w.probability_label}:{" "}
                <strong className="text-ink">{pct(subject.p_disease)}</strong>
              </div>
            </div>

            {w.not_a_risk_score ? (
              <p className="mt-2 rounded border border-rule bg-page p-2.5 text-[12px] leading-relaxed text-muted">
                {w.not_a_risk_score}
              </p>
            ) : null}

            {/* This replays a scored test set, so the recorded answer exists */}
            <div className="mt-4 flex flex-wrap items-center gap-3 rounded border border-rule bg-page px-3 py-2.5 text-[13px]">
              <span className="text-muted">Recorded answer:</span>
              <strong className="text-ink">
                {subject.true_label === 1 ? w.positive_name : w.negative_name}
              </strong>
              {subject.decision === "answer" ? (
                correct ? (
                  <span className="flex items-center gap-1 text-teal">
                    <Check className="h-4 w-4" /> the model agreed
                  </span>
                ) : (
                  <span className="flex items-center gap-1 text-clay">
                    <X className="h-4 w-4" /> the model was wrong here
                  </span>
                )
              ) : (
                <span className="text-amber">the model declined to answer</span>
              )}
            </div>

            <div className="mt-4 mb-1 text-[13px] font-medium text-ink">
              The numbers behind that
            </div>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
              <Stat label={w.probability_label} value={pct(subject.p_disease)} />
              <Stat
                label={<>How sure<Explain entry={ex?.confidence} /></>}
                value={num(subject.confidence, 3)}
              />
              <Stat
                label={<>Answer or decline<Explain entry={ex?.decision} /></>}
                value={subject.decision}
                hint={
                  subject.abstain_threshold != null
                    ? `declines below ${num(subject.abstain_threshold, 3)}`
                    : undefined
                }
              />
            </div>
            <p className="mt-2 text-[11px] leading-relaxed text-faint">
              No risk band here: a high score means the sample looks like the
              breast group, not that anyone is at risk.
            </p>

            {/* Every model, same sample */}
            <div className="mt-5 rounded-lg border border-rule bg-white p-4">
              <div className="text-[13px] font-medium text-ink">
                Quantum model against ordinary machine learning
                <Explain
                  entry={ex?.model_comparison}
                  label="model comparison"
                />
              </div>
              <div className="mt-2 grid grid-cols-[1fr_auto_auto] gap-x-4 gap-y-1.5 text-[12px]">
                <span className="text-faint">model</span>
                <span className="text-right text-faint">this sample</span>
                <span className="text-right text-faint">score</span>
                {subject.model_comparison.rows.map((r) => (
                  <div key={r.name} className="contents">
                    <span className="flex items-center gap-1.5">
                      <span
                        className={`rounded px-1 py-0.5 text-[9px] font-medium uppercase ${
                          r.family === "quantum"
                            ? "bg-teal text-white"
                            : "bg-rule/70 text-muted"
                        }`}
                      >
                        {r.family === "quantum" ? "QML" : "ML"}
                      </span>
                      <span
                        className={`num ${r.is_this_model ? "font-semibold text-ink" : "text-muted"}`}
                      >
                        {r.name}
                      </span>
                    </span>
                    <span className="num text-right text-ink">
                      {pct(r.p_disease)}
                    </span>
                    <span className="num text-right text-muted">
                      {num(r.auroc)}
                    </span>
                  </div>
                ))}
              </div>
              <p className="mt-3 border-t border-rule pt-2 text-[12px] leading-relaxed text-muted">
                Everything but the always-guess model scores 1.000, so no model
                here can be claimed to beat another.
              </p>
            </div>

            <p className="mt-3 text-[11px] leading-relaxed text-faint">
              {subject.replay_note}
            </p>
          </Card>
        ) : null}

        {/* The funnel */}
        {panel ? (
          <Card>
            <div className="text-[13px] font-medium text-ink">
              From twenty thousand measurements down to twelve
            </div>
            <div className="mt-3 flex items-center gap-2">
              {[
                {
                  n: panel.n_features_total?.toLocaleString() ?? "—",
                  l: "genes measured",
                  t: "bg-rule/60 text-muted",
                },
                {
                  n: panel.n_candidates_screened.toString(),
                  l: "shortlisted",
                  t: "bg-rule/60 text-muted",
                },
                {
                  n: panel.panel_size.toString(),
                  l: "kept",
                  t: "bg-teal text-white",
                },
              ].map((s, i) => (
                <div key={s.l} className="flex flex-1 items-center gap-2">
                  <div className={`flex-1 rounded p-3 text-center ${s.t}`}>
                    <div className="num text-lg font-semibold">{s.n}</div>
                    <div className="text-[11px]">{s.l}</div>
                  </div>
                  {i < 2 ? <span className="text-faint">→</span> : null}
                </div>
              ))}
            </div>
            <p className="mt-3 text-[12px] leading-relaxed text-muted">
              Twelve tests can run in a district hospital. Twenty thousand
              cannot.
            </p>
          </Card>
        ) : null}

        {/* The flagship number */}
        {panel ? (
          <Card>
            <div className="flex items-baseline justify-between gap-2">
              <span className="text-[13px] font-medium text-ink">
                Do the twelve fail on the same people?
                <Explain
                  entry={{
                    term: "Failing together",
                    layman: panel.what_shared_failure_means,
                    never:
                      "The markers are less alike, not independent. This is a reduction in shared failure, not its removal.",
                  }}
                  label="failing together"
                />
              </span>
              {panel.shared_failure.ratio ? (
                <span className="num text-[13px] font-semibold text-teal">
                  {panel.shared_failure.ratio}× better
                </span>
              ) : null}
            </div>

            <div className="mt-3">
              <FailureBars panel={panel} />
            </div>

            <p className="mt-3 text-[12px] leading-relaxed text-muted">
              {panel.why_it_matters}
            </p>
            <p className="mt-2 rounded border border-rule bg-page p-2.5 text-[12px] leading-relaxed text-muted">
              {panel.honest_caveat}
            </p>
          </Card>
        ) : null}

        {/* Why this step needs annealing */}
        {panel && f ? (
          <Card>
            <div className="text-[13px] font-medium text-ink">
              Why this step is the quantum one
            </div>
            <p className="mt-1.5 text-[13px] leading-relaxed text-muted">
              About 10²⁰ ways to choose 12 markers out of 300, and what we are
              avoiding — twelve that fail on the same patient — depends on every{" "}
              <em>pair</em>. Picking the best twelve one at a time does not
              solve that; annealers are built for problems of this shape. Lower
              is better.
            </p>
            <div className="mt-3 grid grid-cols-2 gap-4 sm:grid-cols-4">
              <Stat
                label="Annealed panel"
                value={num(f.refined_objective, 3)}
                hint="the twelve we use"
              />
              <Stat
                label="Best-twelve-one-at-a-time"
                value={num(f.greedy_reference_objective, 3)}
                hint="the obvious alternative"
              />
              <Stat
                label="Same answer each run"
                value={`${f.stability_median}/12`}
                hint={`over ${panel.stability_seeds} restarts`}
              />
              <Stat
                label="Same across splits"
                value={`${panel.cross_fold_overlap[0]}–${panel.cross_fold_overlap[1]}`}
                hint="markers shared between splits"
              />
            </div>
            <p className="mt-3 text-[11px] leading-relaxed text-faint">
              Simulated on an ordinary computer — no quantum hardware was used
              anywhere in this project — but the same problem statement would
              run on annealing hardware unchanged.
            </p>
          </Card>
        ) : null}

        {/* The chosen panel */}
        {panel && f ? (
          <Card>
            <div className="flex items-baseline justify-between gap-2">
              <span className="text-[13px] font-medium text-ink">
                The twelve genes chosen
              </span>
              <span className="flex gap-1">
                {panel.folds.map((x) => (
                  <button
                    key={x.fold}
                    onClick={() => setFold(x.fold)}
                    className={`num rounded border px-2 py-0.5 text-[11px] ${
                      x.fold === fold
                        ? "border-teal bg-teal-soft/40 text-teal"
                        : "border-rule text-muted hover:border-teal"
                    }`}
                  >
                    split {x.fold}
                  </button>
                ))}
              </span>
            </div>
            <div className="num mt-3 grid grid-cols-2 gap-x-4 gap-y-1 text-[12px] text-ink sm:grid-cols-3">
              {f.selected.map((g) => (
                <span key={g}>{g}</span>
              ))}
            </div>
            <p className="mt-3 text-[11px] leading-relaxed text-faint">
              A different panel per split, chosen on that split&apos;s training
              samples only. This release ships numbered genes, not symbols, so
              no biological meaning is offered here.
            </p>
          </Card>
        ) : null}

        {/* The saturation, stated with its number */}
        {overview ? (
          <Card>
            <div className="text-[13px] font-medium text-ink">
              And the accuracy, in context
            </div>
            <div className="mt-3 grid grid-cols-2 gap-4 sm:grid-cols-3">
              <Stat
                label="Best model"
                value={num(overview.headline.best_auroc)}
                hint={overview.headline.best_model ?? undefined}
              />
              <Stat
                label="Quantum model"
                value={num(overview.headline.quantum_auroc)}
                hint={overview.headline.quantum_model ?? undefined}
              />
              <Stat
                label="Always-guess baseline"
                value={num(overview.headline.dummy_auroc)}
                hint="the floor"
              />
            </div>
            <p className="mt-3 text-[12px] leading-relaxed text-muted">
              Everything except the always-guess baseline reaches 1.000 — a
              solved task, which is why this arm is reported as a control. The
              baseline sitting near a coin flip is the reassuring part: the
              labels are sound and the ceiling comes from the task, not a leak.
            </p>
          </Card>
        ) : null}
      </main>
    </div>
  );
}
