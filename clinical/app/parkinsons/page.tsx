"use client";

/**
 * Parkinson's voice screening — arm B.
 *
 * WHY THIS ARM EARNS A CLINICAL ROUTE. It is the only arm besides the ECG one
 * with healthy controls, and unlike the gene arm it does not saturate: the
 * models separate at around 0.81 while the always-guess baseline sits at 0.47.
 * A voice recording is also about as cheap as a screening test gets, which is
 * link 1 of the pitch.
 *
 * WHY IT IS A REPLAY. artifacts/inference/ holds a fitted bundle for arm C
 * only. There is no exported model for arm B, so this route serves the
 * probability the pipeline already computed for each held-out subject rather
 * than pretending to score one now. The banner says so on every subject.
 *
 * NO SIGN INVERSION HAPPENS HERE. On this arm the positive class IS the
 * disease, so `p_disease` arrives already oriented from backend/app/replay.py
 * and this file never computes 1 - p.
 *
 * THE TRUE LABEL IS SHOWN. This replays a scored test set, so the recorded
 * answer exists and hiding it would make the screen look like a live
 * prediction it is not. When the model is wrong, the screen says it is wrong.
 */

import { useCallback, useEffect, useState } from "react";
import { AudioLines, Check, X } from "lucide-react";

import { fetchApi } from "@/lib/api";
import type {
  ReplayOverview,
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

const ARM = "B";

const TIER_TEXT: Record<string, string> = {
  high_concern: "text-clay",
  indeterminate: "text-amber",
  low_concern: "text-teal",
};

const TIER_FRAME: Record<string, string> = {
  high_concern: "border-clay/30 bg-clay-soft",
  indeterminate: "border-amber/30 bg-amber-soft",
  low_concern: "border-teal/30 bg-teal-soft/40",
};

/** Layer 1, worded from the tier and the decision only. */
function verdict(s: ReplaySubject) {
  if (s.decision === "abstain") {
    return {
      line: "The system will not call this one.",
      why: "The recording sits too close to the line the model draws, so it declines instead of guessing.",
    };
  }
  if (s.clinical_tier === "high_concern") {
    return {
      line: "This voice sample does not look like the healthy ones.",
      why: "It falls in the band where most of the recordings this model was tested on came from people with Parkinson's.",
    };
  }
  if (s.clinical_tier === "low_concern") {
    return {
      line: "This voice sample looks like the healthy ones.",
      why: "It falls in the band where most of the recordings this model was tested on came from healthy people.",
    };
  }
  return {
    line: "This voice sample falls between the two cut-offs.",
    why: "Neither the reassuring band nor the concerning one. Both cut-offs were fixed before any of this ran.",
  };
}

export default function Parkinsons() {
  const [overview, setOverview] = useState<ReplayOverview | null>(null);
  const [list, setList] = useState<ReplaySubjects | null>(null);
  const [subject, setSubject] = useState<ReplaySubject | null>(null);
  const [vocab, setVocab] = useState<Vocabulary | null>(null);
  const [pipeline, setPipeline] = useState<ReplayPipeline | null>(null);
  const [loading, setLoading] = useState(false);
  const [viewerIndex, setViewerIndex] = useState<number | null>(null);
  const [viewerOpen, setViewerOpen] = useState(false);
  const [ran, setRan] = useState(false);

  useEffect(() => {
    fetchApi<ReplayOverview>("/replay/overview", { arm: ARM }).then((r) => {
      if (r.state === "ready") setOverview(r.data);
    });
    fetchApi<ReplaySubjects>("/replay/subjects", { arm: ARM, limit: 12 }).then(
      (r) => {
        if (r.state === "ready") setList(r.data);
      },
    );
    fetchApi<Vocabulary>("/clinical/vocabulary").then((r) => {
      if (r.state === "ready") setVocab(r.data);
    });
    fetchApi<ReplayPipeline>("/replay/pipeline", { arm: ARM }).then((r) => {
      if (r.state === "ready") setPipeline(r.data);
    });
  }, []);

  // Fetch immediately, but hold the result behind the pipeline walkthrough so
  // the demo reads as a sequence. The number is final before the animation
  // starts -- nothing here is waiting on a computation.
  const open = useCallback((index: number) => {
    setLoading(true);
    setSubject(null);
    setRan(false);
    fetchApi<ReplaySubject>("/replay/subject", { arm: ARM, index }).then((r) => {
      if (r.state === "ready") setSubject(r.data);
      setLoading(false);
    });
  }, []);

  // Clears the picked subject and its result, so the page reads as a fresh
  // walkthrough rather than one that already answered. Nothing is re-fetched
  // -- the subject list and pipeline explainer are the same for anyone next.
  const reset = useCallback(() => {
    setViewerIndex(null);
    setViewerOpen(false);
    setSubject(null);
    setRan(false);
    setLoading(false);
  }, []);

  const ex = vocab?.explain;
  const v = subject ? verdict(subject) : null;
  const correct =
    subject != null &&
    subject.decision === "answer" &&
    (subject.p_disease >= 0.5) === (subject.true_label === 1);

  return (
    <div className="min-h-screen">
      <header className="no-print border-b border-rule bg-white px-5 py-3">
        <div className="mx-auto flex max-w-[760px] items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <AudioLines className="h-5 w-5 text-teal" />
            <span className="font-semibold text-ink">
              Sigil · Voice screening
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
        {/* What this arm is */}
        {overview ? (
          <Card>
            <h1 className="text-base font-semibold text-ink">
              {overview.title}
            </h1>
            <p className="mt-1.5 text-[13px] leading-relaxed text-muted">
              {overview.narrative.what_it_is}{" "}
              {overview.narrative.why_it_is_a_screening_story}
            </p>

            <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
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
                hint="dummy — the floor"
              />
              <Stat
                label="Panel"
                value={overview.headline.panel_size ?? "—"}
                hint="markers per subject"
              />
            </div>

            <p className="mt-3 text-[12px] leading-relaxed text-faint">
              {overview.narrative.what_it_does_demonstrate}
            </p>
          </Card>
        ) : null}

        {/* The pipeline, as an explanation, before anything is chosen */}
        {pipeline && !loading && !subject ? (
          <ArmPipeline data={pipeline} />
        ) : null}

        {/* Pick a subject */}
        <Card>
          <div className="text-[13px] font-medium text-ink">
            Pick someone the model never trained on
            <Explain entry={ex?.held_out} label="held out" />
          </div>
          <p className="mt-0.5 text-[12px] text-muted">
            Opens the twelve measurements the model reads. Look at them, then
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
              Twelve of {list.n_total.toLocaleString()} scored recordings,
              spread across the five splits.
            </p>
          ) : null}
        </Card>

        {/* The walkthrough. Runs once a subject is chosen and gates the
            result, so the demo reads as a sequence -- but the probability is
            already fetched and final before the first stage appears. */}
        {pipeline && (loading || subject) ? (
          <ArmPipeline
            data={pipeline}
            runnable
            onFinish={() => setRan(true)}
          />
        ) : null}

        {loading ? (
          <Card>
            <p className="text-[13px] text-muted">Reading the stored result…</p>
          </Card>
        ) : null}

        {/* The result */}
        {subject && v && ran ? (
          <Card>
            <div
              className={`rounded-lg border p-4 ${TIER_FRAME[subject.clinical_tier]}`}
            >
              <p
                className={`text-[18px] font-semibold leading-snug ${TIER_TEXT[subject.clinical_tier]}`}
              >
                {v.line}
              </p>
              <p className="mt-1.5 text-[13px] leading-relaxed text-ink">
                {v.why}
              </p>
              <div className="num mt-3 border-t border-rule/70 pt-2 text-[13px] text-muted">
                Chance this person has Parkinson&apos;s:{" "}
                <strong className="text-ink">{pct(subject.p_disease)}</strong>
              </div>
            </div>

            {/* Because this is a replay, the recorded answer exists. Show it. */}
            <div className="mt-4 flex flex-wrap items-center gap-3 rounded border border-rule bg-page px-3 py-2.5 text-[13px]">
              <span className="text-muted">Recorded answer:</span>
              <strong className="text-ink">{subject.true_label_name}</strong>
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
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <Stat
                label={<>Chance affected<Explain entry={ex?.p_abnormal} /></>}
                value={pct(subject.p_disease)}
              />
              <Stat
                label={<>What that reads as<Explain entry={ex?.clinical_tier} /></>}
                value={
                  <span className={TIER_TEXT[subject.clinical_tier]}>
                    {subject.clinical_tier.replace("_", " ")}
                  </span>
                }
                hint="band fixed before any of this ran"
              />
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

            {/* Quantum vs ordinary ML, same subject */}
            <div className="mt-5 rounded-lg border border-rule bg-white p-4">
              <div className="text-[13px] font-medium text-ink">
                Quantum model against ordinary machine learning
                <Explain entry={ex?.model_comparison} label="model comparison" />
              </div>
              <div className="mt-2 grid grid-cols-[1fr_auto_auto] gap-x-4 gap-y-1.5 text-[12px]">
                <span className="text-faint">model</span>
                <span className="text-right text-faint">this subject</span>
                <span className="text-right text-faint">score</span>
                {subject.model_comparison.rows.map((r) => {
                  const best = r.name === subject.model_comparison.best_auroc_model;
                  return (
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
                      <span
                        className={`num text-right ${best ? "font-semibold text-ink" : "text-muted"}`}
                      >
                        {num(r.auroc)}
                        {best ? " ◆" : ""}
                      </span>
                    </div>
                  );
                })}
              </div>
              <p className="mt-3 border-t border-rule pt-2 text-[12px] leading-relaxed text-muted">
                The quantum model is not the best one here —{" "}
                <span className="num">
                  {subject.model_comparison.best_auroc_model}
                </span>{" "}
                scores higher. We show the whole table, not just the flattering
                comparison.
              </p>
            </div>

            <p className="mt-3 text-[11px] leading-relaxed text-faint">
              {subject.replay_note}
            </p>
          </Card>
        ) : null}
      </main>
    </div>
  );
}
