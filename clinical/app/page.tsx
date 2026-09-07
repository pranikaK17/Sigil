"use client";

/**
 * The clinical workup. ONE page, ONE vertical column, FIVE sections.
 *
 * The sections reveal as they complete and collapse to a single line once they
 * are behind you. There is no sidebar, there are no tabs, and the URL does not
 * change during a workup -- a clinician working one patient should never be
 * navigating. The only other route in this app is the printable report.
 *
 * WHAT THIS FILE MUST NEVER DO. It must never compute `1 - p`. Arm C's
 * positive class is NORM, the HEALTHY class, and a screen that inverts a
 * probability itself is how "Risk tier: High" once shipped meaning "this
 * patient is fine". Every number rendered here arrives already oriented from
 * backend/app/clinical.py: `p_abnormal` is the clinical number, each
 * condition's `p_present` is P(that condition present), and the NORM row
 * carries `higher_is_reassuring` rather than being flipped.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  Activity,
  CheckCircle2,
  CircleDashed,
  FileText,
  Loader2,
  Upload,
} from "lucide-react";

import { apiUrl, fetchApi } from "@/lib/api";
import type {
  LiveRecords,
  StageEvent,
  Workup,
  WorkupResponse,
} from "@/lib/types";
import { Card, Chip, Disclaimer, Note, Stat, num, pct } from "@/components/Ui";
import Gauge from "@/components/Gauge";

const STEPS = ["Intake", "Recording", "Extraction", "Findings", "Next step"];

type Intake = {
  age: string;
  sex: string;
  height_cm: string;
  weight_kg: string;
  infarction_stadium1: string;
};

const EMPTY_INTAKE: Intake = {
  age: "",
  sex: "",
  height_cm: "",
  weight_kg: "",
  infarction_stadium1: "",
};

// ---------------------------------------------------------------------------
// The rail
// ---------------------------------------------------------------------------

function Rail({ step }: { step: number }) {
  return (
    <div className="no-print sticky top-0 z-10 border-b border-rule bg-page/95 px-5 py-2 backdrop-blur">
      <ol className="mx-auto flex max-w-[760px] items-center gap-1 text-[12px]">
        {STEPS.map((label, i) => {
          const n = i + 1;
          const state = n < step ? "done" : n === step ? "active" : "pending";
          return (
            <li key={label} className="flex flex-1 items-center gap-1.5">
              <span
                className={
                  state === "done"
                    ? "flex h-5 w-5 items-center justify-center rounded-full bg-teal text-[11px] text-white"
                    : state === "active"
                      ? "flex h-5 w-5 items-center justify-center rounded-full border-2 border-teal text-[11px] font-semibold text-teal"
                      : "flex h-5 w-5 items-center justify-center rounded-full border border-rule text-[11px] text-faint"
                }
              >
                {n}
              </span>
              <span
                className={
                  state === "pending" ? "text-faint" : "font-medium text-ink"
                }
              >
                {label}
              </span>
              {n < STEPS.length ? (
                <span className="h-px flex-1 bg-rule" />
              ) : null}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

// ---------------------------------------------------------------------------
// A section: expanded when active, one line when behind you
// ---------------------------------------------------------------------------

function Section({
  n,
  title,
  step,
  summary,
  onEdit,
  children,
}: {
  n: number;
  title: string;
  step: number;
  summary?: string;
  onEdit?: () => void;
  children: React.ReactNode;
}) {
  const active = n === step;
  const done = n < step;

  if (done) {
    return (
      <div className="flex items-center gap-3 rounded-lg border border-rule bg-white px-4 py-2.5">
        <CheckCircle2 className="h-4 w-4 shrink-0 text-teal" />
        <span className="w-24 shrink-0 text-[13px] font-medium text-ink">
          {title}
        </span>
        <span className="num flex-1 truncate text-[13px] text-muted">
          {summary}
        </span>
        {onEdit ? (
          <button
            onClick={onEdit}
            className="no-print text-[12px] text-teal underline underline-offset-2"
          >
            edit
          </button>
        ) : null}
      </div>
    );
  }

  if (!active) {
    return (
      <div className="flex items-center gap-3 rounded-lg border border-dashed border-rule px-4 py-2.5 opacity-50">
        <CircleDashed className="h-4 w-4 shrink-0 text-faint" />
        <span className="w-24 shrink-0 text-[13px] font-medium text-faint">
          {title}
        </span>
        <span className="flex-1 text-[13px] text-faint">pending</span>
      </div>
    );
  }

  return (
    <Card>
      <div className="mb-3 flex items-baseline gap-2">
        <span className="flex h-5 w-5 items-center justify-center rounded-full bg-teal text-[11px] text-white">
          {n}
        </span>
        <h2 className="text-base font-semibold text-ink">{title}</h2>
      </div>
      {children}
    </Card>
  );
}

// ---------------------------------------------------------------------------

export default function Workspace() {
  const [step, setStep] = useState(1);
  const [intake, setIntake] = useState<Intake>(EMPTY_INTAKE);
  const [ecgId, setEcgId] = useState("");
  const [files, setFiles] = useState<{ hea: File | null; dat: File | null }>({
    hea: null,
    dat: null,
  });
  const [records, setRecords] = useState<LiveRecords | null>(null);
  const [stages, setStages] = useState<StageEvent[]>([]);
  const [result, setResult] = useState<WorkupResponse | null>(null);
  const [running, setRunning] = useState(false);
  const source = useRef<EventSource | null>(null);

  useEffect(() => {
    fetchApi<LiveRecords>("/live/records", { limit: 12 }).then((r) => {
      if (r.state === "ready") setRecords(r.data);
    });
    return () => source.current?.close();
  }, []);

  const reset = useCallback(() => {
    source.current?.close();
    setStep(1);
    setIntake(EMPTY_INTAKE);
    setEcgId("");
    setFiles({ hea: null, dat: null });
    setStages([]);
    setResult(null);
    setRunning(false);
  }, []);

  // --- run: a held-out record streams; an upload posts ---------------------
  const runRecord = useCallback(
    (id: string) => {
      setStages([]);
      setResult(null);
      setRunning(true);
      setStep(3);
      source.current?.close();

      const url = apiUrl("/clinical/stream", {
        ecg_id: id,
        intake: JSON.stringify(intake),
      });
      const es = new EventSource(url);
      source.current = es;
      es.onmessage = (m) => {
        const ev = JSON.parse(m.data) as StageEvent;
        setStages((prev) => [...prev, ev]);
        if (ev.event === "done") {
          setResult(ev.payload);
          setRunning(false);
          es.close();
          if (ev.payload.ready) setStep(4);
        }
      };
      es.onerror = () => {
        setRunning(false);
        es.close();
      };
    },
    [intake],
  );

  const runUpload = useCallback(async () => {
    if (!files.hea || !files.dat) return;
    setStages([]);
    setResult(null);
    setRunning(true);
    setStep(3);

    const form = new FormData();
    form.append("hea", files.hea);
    form.append("dat", files.dat);
    try {
      const response = await fetch(apiUrl("/clinical/workup/upload"), {
        method: "POST",
        body: form,
      });
      const payload = (await response.json()) as WorkupResponse;
      setResult(payload);
      // The upload path cannot stream -- EventSource cannot POST a file. The
      // stage timings in the payload are the SAME measurements the stream
      // emits, so they are rendered the same way rather than hidden.
      if (payload.ready && payload.timings_ms) {
        setStages(
          Object.entries(payload.timings_ms).map(([stage, ms]) => ({
            event: "stage" as const,
            stage,
            title: stage.replace(/_/g, " "),
            detail: "",
            ms,
            measured_after_completion: true,
          })),
        );
      }
      if (payload.ready) setStep(4);
    } catch {
      setResult({ ready: false, refused: "could not reach the API" });
    }
    setRunning(false);
  }, [files]);

  const ok = result && result.ready ? (result as Workup) : null;
  const refused = result && !result.ready ? result : null;

  return (
    <div className="min-h-screen">
      <header className="no-print border-b border-rule bg-white px-5 py-3">
        <div className="mx-auto flex max-w-[760px] items-center justify-between">
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-teal" />
            <span className="font-semibold text-ink">
              Egreen Quanta · Clinical Workup
            </span>
          </div>
          <button
            onClick={reset}
            className="rounded border border-rule px-3 py-1 text-[13px] text-muted hover:border-teal hover:text-teal"
          >
            New workup
          </button>
        </div>
      </header>
      <Disclaimer />
      <Rail step={step} />

      <main className="mx-auto max-w-[760px] space-y-3 px-5 py-6">
        {/* ---------------------------------------------------- 1 Intake */}
        <Section
          n={1}
          title="Patient"
          step={step}
          summary={
            [
              intake.age && `${intake.age} y`,
              intake.sex,
              intake.height_cm && `${intake.height_cm} cm`,
              intake.weight_kg && `${intake.weight_kg} kg`,
            ]
              .filter(Boolean)
              .join(" · ") || "no intake recorded"
          }
          onEdit={() => setStep(1)}
        >
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {(
              [
                ["age", "Age (years)"],
                ["sex", "Sex"],
                ["height_cm", "Height (cm)"],
                ["weight_kg", "Weight (kg)"],
                ["infarction_stadium1", "Infarction stage"],
              ] as [keyof Intake, string][]
            ).map(([key, label]) => (
              <label key={key} className="block">
                <span className="flex items-center gap-1.5 text-[12px] text-muted">
                  {label}
                  <Chip title="This field enters no model.">
                    recorded · not scored
                  </Chip>
                </span>
                <input
                  value={intake[key]}
                  onChange={(e) =>
                    setIntake({ ...intake, [key]: e.target.value })
                  }
                  className="num mt-1 w-full rounded border border-rule px-2 py-1.5 text-[14px] outline-none focus:border-teal"
                />
              </label>
            ))}
          </div>
          <Note>
            None of these fields enters the model. All 120 features are computed
            from the waveform alone — which is why one recording can be scored
            without a reference population. They are recorded because a
            clinician reading the report needs the context, not because the
            model used them.
          </Note>
          <button
            onClick={() => setStep(2)}
            className="mt-4 rounded bg-teal px-4 py-1.5 text-[14px] font-medium text-white"
          >
            Continue
          </button>
        </Section>

        {/* ------------------------------------------------- 2 Recording */}
        <Section
          n={2}
          title="Recording"
          step={step}
          summary={
            files.hea
              ? `${files.hea.name} · uploaded`
              : ecgId
                ? `ecg_id ${ecgId} · 12 leads · 100 Hz`
                : "none"
          }
          onEdit={() => setStep(2)}
        >
          <div className="rounded border border-rule bg-page px-3 py-2 text-[12px] text-muted">
            <strong className="text-ink">What this model accepts.</strong> A
            WFDB pair (<code>.hea</code> + <code>.dat</code>), 12 leads in the
            order I, II, III, aVR, aVL, aVF, V1–V6, 1,000 samples at 100 Hz.
            Anything else is refused rather than resampled: every frequency
            feature is read off the 100 Hz FFT grid, so resampling would change
            40 of the 120 features. That is stated here, before you upload,
            rather than after a rejection.
          </div>

          <div className="mt-4">
            <div className="text-[13px] font-medium text-ink">
              Pick a held-out recording
            </div>
            <Note>
              {records?.note ??
                "Each recording is scored by the one fold that held it out."}
            </Note>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {(records?.records ?? []).map((r) => (
                <button
                  key={r.ecg_id}
                  onClick={() => {
                    setEcgId(r.ecg_id);
                    setFiles({ hea: null, dat: null });
                    runRecord(r.ecg_id);
                  }}
                  className="num rounded border border-rule px-2.5 py-1 text-[13px] hover:border-teal hover:text-teal"
                >
                  {r.ecg_id}
                  <span className="ml-1 text-[11px] text-faint">
                    f{r.held_out_fold}
                  </span>
                </button>
              ))}
            </div>
          </div>

          <div className="mt-5 border-t border-rule pt-4">
            <div className="flex items-center gap-1.5 text-[13px] font-medium text-ink">
              <Upload className="h-4 w-4 text-teal" /> Or upload a pair
            </div>
            <div className="mt-2 flex flex-wrap items-center gap-3 text-[13px]">
              <label className="cursor-pointer rounded border border-rule px-2.5 py-1 hover:border-teal">
                {files.hea ? files.hea.name : "choose .hea"}
                <input
                  type="file"
                  accept=".hea"
                  className="hidden"
                  onChange={(e) =>
                    setFiles({ ...files, hea: e.target.files?.[0] ?? null })
                  }
                />
              </label>
              <label className="cursor-pointer rounded border border-rule px-2.5 py-1 hover:border-teal">
                {files.dat ? files.dat.name : "choose .dat"}
                <input
                  type="file"
                  accept=".dat"
                  className="hidden"
                  onChange={(e) =>
                    setFiles({ ...files, dat: e.target.files?.[0] ?? null })
                  }
                />
              </label>
              <button
                disabled={!files.hea || !files.dat}
                onClick={runUpload}
                className="rounded bg-teal px-3 py-1.5 font-medium text-white disabled:opacity-40"
              >
                Score
              </button>
            </div>
          </div>
        </Section>

        {/* ------------------------------------------------ 3 Extraction */}
        <Section
          n={3}
          title="Extraction"
          step={step}
          summary={
            ok?.timings_ms
              ? `${Object.values(ok.timings_ms)
                  .reduce((a, b) => a + b, 0)
                  .toFixed(0)} ms measured · ${ok.conditions?.circuit_evaluations ?? 1} circuit evaluation(s)`
              : "not run"
          }
          onEdit={() => setStep(3)}
        >
          <ol className="space-y-2">
            {stages
              .filter((s) => s.event === "stage")
              .map((s) => {
                const stage = s as Extract<StageEvent, { event: "stage" }>;
                return (
                  <li
                    key={stage.stage}
                    className="flex items-start gap-3 border-b border-rule pb-2 last:border-0"
                  >
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-teal" />
                    <div className="flex-1">
                      <div className="text-[13px] font-medium text-ink">
                        {stage.title}
                      </div>
                      {stage.detail ? (
                        <div className="text-[12px] text-muted">
                          {stage.detail}
                        </div>
                      ) : null}
                    </div>
                    <div className="num text-[13px] text-muted">
                      {stage.ms.toFixed(1)} ms
                    </div>
                  </li>
                );
              })}
            {running ? (
              <li className="flex items-center gap-2 text-[13px] text-muted">
                <Loader2 className="h-4 w-4 animate-spin text-teal" />
                Scoring in the inference process…
              </li>
            ) : null}
          </ol>

          {stages.some((s) => s.event === "stage") ? (
            <Note>
              Every millisecond above was measured by a stopwatch inside the
              inference process, after the work finished. Nothing here is an
              animated estimate of progress it could not time.
            </Note>
          ) : null}

          {refused ? (
            <div className="mt-4 rounded border border-amber/30 bg-amber-soft p-4">
              <div className="text-[13px] font-semibold text-amber">
                This recording was not scored.
              </div>
              <p className="mt-1 text-[13px] text-amber">
                {refused.refused ?? refused.needs}
              </p>
              <p className="mt-2 text-[12px] text-muted">
                Refusing is the designed behaviour. The alternative — coercing a
                recording into a shape the model was never fitted on — returns a
                confident number that means nothing.
              </p>
            </div>
          ) : null}

          {ok?.markers ? <MarkerStrip markers={ok.markers} /> : null}
          {ok ? (
            <button
              onClick={() => setStep(4)}
              className="mt-4 rounded bg-teal px-4 py-1.5 text-[14px] font-medium text-white"
            >
              See findings
            </button>
          ) : null}
        </Section>

        {/* -------------------------------------------------- 4 Findings */}
        <Section
          n={4}
          title="Findings"
          step={step}
          summary={
            ok
              ? `P(abnormal) ${pct(ok.p_abnormal)} · ${ok.clinical_tier.replace("_", " ")}`
              : "not computed"
          }
          onEdit={() => setStep(4)}
        >
          {ok ? <Findings w={ok} onNext={() => setStep(5)} /> : null}
        </Section>

        {/* ------------------------------------------------- 5 Next step */}
        <Section
          n={5}
          title="Next step"
          step={step}
          summary={
            ok?.escalation ? `rung ${ok.escalation.rung_reached}` : "not computed"
          }
        >
          {ok ? <NextStep w={ok} ecgId={ecgId} /> : null}
        </Section>
      </main>
    </div>
  );
}

// ---------------------------------------------------------------------------

function MarkerStrip({ markers }: { markers: NonNullable<Workup["markers"]> }) {
  return (
    <div className="mt-5">
      <div className="text-[13px] font-medium text-ink">
        The 12 markers, against the training distribution
      </div>
      <div className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1.5 sm:grid-cols-3">
        {markers.map((m) => (
          <div key={m.marker}>
            <div className="num flex items-baseline justify-between text-[12px]">
              <span className="text-ink">{m.marker}</span>
              <span className="text-muted">p{m.train_percentile.toFixed(0)}</span>
            </div>
            <div className="relative h-1.5 rounded-full bg-rule">
              <div
                className="absolute top-0 h-1.5 w-1 rounded-full bg-teal"
                style={{ left: `${Math.min(99, m.train_percentile)}%` }}
              />
            </div>
          </div>
        ))}
      </div>
      <Note>
        Position is this recording&apos;s percentile within the training
        recordings for that marker. The bar is a reference range, not a
        judgement: a marker at the 5th percentile is unusual, not abnormal.
      </Note>
    </div>
  );
}

function Findings({ w, onNext }: { w: Workup; onNext: () => void }) {
  const norm = w.conditions?.rows.find((r) => r.condition === "NORM");
  const others = w.conditions?.rows.filter((r) => r.condition !== "NORM") ?? [];

  return (
    <div>
      {/* The headline number and the decision */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <Stat label="P(abnormal)" value={pct(w.p_abnormal)} />
        <Stat
          label="Clinical reading"
          value={
            <span
              className={
                w.clinical_tier === "high_concern"
                  ? "text-clay"
                  : w.clinical_tier === "indeterminate"
                    ? "text-amber"
                    : "text-teal"
              }
            >
              {w.clinical_tier.replace("_", " ")}
            </span>
          }
          hint={`sealed tier '${w.sealed_tier}' on P(normal)`}
        />
        <Stat label="Confidence" value={num(w.confidence, 3)} />
        <Stat
          label="Decision"
          value={w.decision}
          hint={
            w.abstain_threshold != null
              ? `abstains below ${num(w.abstain_threshold, 3)}`
              : undefined
          }
        />
      </div>

      {w.decision === "abstain" ? (
        <div className="mt-4 rounded border border-amber/30 bg-amber-soft p-4">
          <div className="text-[13px] font-semibold text-amber">
            The system declines to answer this recording.
          </div>
          <p className="mt-1 text-[13px] text-amber">{w.action_note}</p>
          <p className="mt-2 text-[12px] text-muted">
            This is a designed outcome, not a failure. At the sealed 90%
            coverage target the model abstains on roughly one recording in
            seven, and the recorded coverage gap is reported rather than
            smoothed away.
          </p>
        </div>
      ) : null}

      {/* NORM, visually separated and first */}
      {norm ? (
        <div className="mt-5">
          <div className="text-[13px] font-medium text-ink">
            Normal ECG — the sealed task
          </div>
          <div className="mt-2">
            <Gauge row={norm} />
          </div>
        </div>
      ) : null}

      {/* The four condition heads */}
      {others.length ? (
        <div className="mt-5">
          <div className="text-[13px] font-medium text-ink">
            Diagnostic superclasses — independent, do not sum to 1
          </div>
          <Note>{w.conditions?.reporting_rule}</Note>
          <div className="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-2">
            {others.map((r) => (
              <Gauge key={r.condition} row={r} />
            ))}
          </div>
        </div>
      ) : null}

      {/* Quantum, without theatre */}
      {w.conditions ? (
        <div className="mt-5 rounded border border-rule bg-page p-4 text-[12px] leading-relaxed text-muted">
          <div className="num text-[13px] font-medium text-ink">
            Quantum kernel — {w.conditions.circuit_evaluations} statevector
            simulation
            {w.conditions.circuit_evaluations === 1 ? "" : "s"}, 12 qubits,{" "}
            {w.timings_ms?.quantum_kernel_and_heads?.toFixed(1) ?? "—"} ms
          </div>
          <p className="mt-1">{w.conditions.cost_note}</p>
          <p className="mt-1">
            The pairwise form of this kernel would need 4,000× more circuit
            evaluations on this arm. Stated as circuit evaluations and runtime,
            never as energy — <code>energy_kwh</code> is null everywhere in this
            project.
          </p>
          <p className="mt-1 font-medium text-amber">
            {w.conditions.simulator_disclosure}
          </p>
        </div>
      ) : null}

      {/* Routing and the comparators */}
      <div className="mt-5 grid gap-3 sm:grid-cols-2">
        <div className="rounded border border-rule p-3 text-[12px] text-muted">
          <div className="text-[13px] font-medium text-ink">Routing</div>
          <p className="mt-1">{w.routing.reason}</p>
          {w.fold_spread ? (
            <p className="num mt-2">
              Fold spread {pct(w.fold_spread.min)} – {pct(w.fold_spread.max)} (
              {num(w.fold_spread.disagreement, 3)} apart). Shown because this
              recording was scored by all five folds.
            </p>
          ) : null}
        </div>
        <div className="rounded border border-rule p-3 text-[12px] text-muted">
          <div className="text-[13px] font-medium text-ink">
            The same recording, other models
          </div>
          <ul className="num mt-1 space-y-0.5">
            {Object.entries(w.comparators).map(([name, c]) => (
              <li key={name}>
                {name}: P(abnormal) {pct(c.p_abnormal)}
              </li>
            ))}
          </ul>
          <p className="mt-2">
            <code>pca12_rbf_svm</code> outscores the quantum arm on this arm
            (0.8314 against 0.8089). It is shown rather than hidden.
          </p>
        </div>
      </div>

      {w.markers ? (
        <Note>
          The per-marker deltas in the previous step are{" "}
          <strong>occlusion</strong> — each marker replaced by its training
          median and the recording re-scored. They are not SHAP, they are not
          additive, and they do not sum to the prediction.
        </Note>
      ) : null}

      <button
        onClick={onNext}
        className="mt-4 rounded bg-teal px-4 py-1.5 text-[14px] font-medium text-white"
      >
        Next step
      </button>
    </div>
  );
}

function NextStep({ w, ecgId }: { w: Workup; ecgId: string }) {
  const e = w.escalation;
  if (!e) {
    return (
      <p className="text-[13px] text-muted">
        Not computed yet. Run:{" "}
        <code>python ml/src/escalation_ladder.py</code>
      </p>
    );
  }

  const rungs = [
    ["1 · Screen", "rbf_svm on the 12 QUBO markers", "12 numbers off one ECG"],
    [
      "2 · Full model",
      "the quantum head over the 12-qubit kernel",
      "one statevector simulation",
    ],
    ["3 · Clinician", "human over-read", "a cardiologist's time"],
  ];

  return (
    <div>
      <div className="space-y-2">
        {rungs.map((r, i) => {
          const reached = i + 1 === e.rung_reached;
          return (
            <div
              key={r[0]}
              className={`flex items-baseline gap-3 rounded border p-3 ${
                reached
                  ? "border-teal bg-teal-soft/40"
                  : "border-rule opacity-60"
              }`}
            >
              <div className="w-32 shrink-0 text-[13px] font-medium text-ink">
                {r[0]}
              </div>
              <div className="flex-1 text-[12px] text-muted">{r[1]}</div>
              <div className="text-[12px] text-faint">{r[2]}</div>
            </div>
          );
        })}
      </div>

      <div className="mt-4 rounded border border-rule bg-page p-4">
        <div className="text-[13px] font-semibold text-ink">
          This recording was resolved at rung {e.rung_reached}.
        </div>
        <p className="mt-1 text-[13px] text-muted">{e.why}</p>
        {e.clipping_note ? (
          <p className="mt-1 text-[12px] text-muted">{e.clipping_note}</p>
        ) : null}
        {e.cohort_share_at_this_rung != null ? (
          <p className="num mt-2 text-[12px] text-muted">
            Across all 21,799 held-out recordings, {pct(e.cohort_share_at_this_rung)}{" "}
            resolve at this rung, at accuracy{" "}
            {num(e.cohort_accuracy_at_this_rung)}.
          </p>
        ) : null}
      </div>

      <div className="mt-4 rounded border border-amber/30 bg-amber-soft p-4">
        <div className="text-[13px] font-semibold text-amber">
          The result we volunteer before anyone asks
        </div>
        <p className="mt-1 text-[13px] text-amber">{e.the_null.statement}</p>
      </div>

      <Note>{e.heading_note}</Note>
      <div className="mt-2 text-[12px] text-muted">
        <span className="font-medium text-ink">We may not claim:</span>{" "}
        {e.may_not_claim.join("; ")}.
      </div>

      {ecgId ? (
        <Link
          href={`/report/${ecgId}`}
          className="mt-4 inline-flex items-center gap-1.5 rounded bg-teal px-4 py-1.5 text-[14px] font-medium text-white"
        >
          <FileText className="h-4 w-4" /> Open report
        </Link>
      ) : (
        <p className="mt-4 text-[12px] text-muted">
          A printable report is available for recordings identified by{" "}
          <code>ecg_id</code>. This workup came from an upload, which this app
          does not store, so it cannot be reproduced from a URL.
        </p>
      )}
    </div>
  );
}
