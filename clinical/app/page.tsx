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
import { Activity, CheckCircle2, CircleDashed, FileText } from "lucide-react";

import { apiUrl, fetchApi } from "@/lib/api";
import type {
  ExplainEntry,
  LiveRecords,
  StageEvent,
  Vocabulary,
  Workup,
  WorkupResponse,
} from "@/lib/types";
import { Card, Disclaimer, Stat, num, pct } from "@/components/Ui";
import Gauge from "@/components/Gauge";
import Headline from "@/components/Headline";
import Signals from "@/components/Signals";
import Explain from "@/components/Explain";
import Pipeline from "@/components/Pipeline";
import ModelCompare from "@/components/ModelCompare";
import QuantumViz from "@/components/QuantumViz";
import EcgViewer from "@/components/EcgViewer";
import RunProgress from "@/components/RunProgress";
import ArmNav from "@/components/ArmNav";

const STEPS = ["Intake", "Recording", "Extraction", "Findings", "Next step"];

type Intake = {
  age: string;
  sex: string;
  height_cm: string;
  weight_kg: string;
};

const EMPTY_INTAKE: Intake = {
  age: "",
  sex: "",
  height_cm: "",
  weight_kg: "",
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
  const [records, setRecords] = useState<LiveRecords | null>(null);
  const [vocab, setVocab] = useState<Vocabulary | null>(null);
  const [viewerOpen, setViewerOpen] = useState(false);
  const [viewerId, setViewerId] = useState<string | null>(null);
  const [stages, setStages] = useState<StageEvent[]>([]);
  const [result, setResult] = useState<WorkupResponse | null>(null);
  const [running, setRunning] = useState(false);
  const source = useRef<EventSource | null>(null);

  useEffect(() => {
    fetchApi<LiveRecords>("/live/records", { limit: 12 }).then((r) => {
      if (r.state === "ready") setRecords(r.data);
    });
    // Layman copy, the classical/quantum split and the "what this means"
    // panel. Served, never written into this directory -- see Meaning.tsx.
    fetchApi<Vocabulary>("/clinical/vocabulary").then((r) => {
      if (r.state === "ready") setVocab(r.data);
    });
    return () => source.current?.close();
  }, []);

  const reset = useCallback(() => {
    source.current?.close();
    setStep(1);
    setIntake(EMPTY_INTAKE);
    setEcgId("");
    setStages([]);
    setResult(null);
    setRunning(false);
    setViewerOpen(false);
    setViewerId(null);
  }, []);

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

  const ok = result && result.ready ? (result as Workup) : null;
  const refused = result && !result.ready ? result : null;

  return (
    <div className="min-h-screen">
      <header className="no-print border-b border-rule bg-white px-5 py-3">
        <div className="mx-auto flex max-w-[760px] items-center justify-between">
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-teal" />
            <span className="font-semibold text-ink">
              Sigil · Clinical Workup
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
      <Rail step={step} />

      <EcgViewer
        ecgId={viewerId}
        open={viewerOpen}
        onClose={() => setViewerOpen(false)}
        onConfirm={(id) => {
          setViewerOpen(false);
          runRecord(id);
        }}
      />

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
              ] as [keyof Intake, string][]
            ).map(([key, label]) => (
              <label key={key} className="block">
                <span className="text-[12px] text-muted">{label}</span>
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
            ecgId
              ? `ecg_id ${ecgId} · 12 leads · 100 Hz`
              : "none"
          }
          onEdit={() => setStep(2)}
        >
          <div className="mt-1">
            <div className="text-[13px] font-medium text-ink">
              Pick a held-out recording
              <Explain entry={vocab?.explain?.held_out} label="held out" />
            </div>
            <p className="mt-0.5 text-[12px] text-muted">
              Opens the 12-lead trace on the right. Look at it, then score it.
            </p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {(records?.records ?? []).map((r) => (
                <button
                  key={r.ecg_id}
                  onClick={() => {
                    setEcgId(r.ecg_id);
                    setViewerId(r.ecg_id);
                    setViewerOpen(true);
                  }}
                  className={`num rounded border px-2.5 py-1 text-[13px] hover:border-teal hover:text-teal ${
                    viewerId === r.ecg_id
                      ? "border-teal bg-teal-soft/40 text-teal"
                      : "border-rule"
                  }`}
                >
                  {r.ecg_id}
                  <span className="ml-1 text-[11px] text-faint">
                    f{r.held_out_fold}
                  </span>
                </button>
              ))}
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
          <RunProgress stages={stages} running={running} />

          {refused ? (
            <div className="mt-4 rounded border border-amber/30 bg-amber-soft p-4">
              <div className="text-[13px] font-semibold text-amber">
                This recording was not scored.
              </div>
              <p className="mt-1 text-[13px] text-amber">
                {refused.refused ?? refused.needs}
              </p>
            </div>
          ) : null}

          {ok?.markers ? (
            <MarkerStrip markers={ok.markers} explain={vocab?.explain?.percentile} />
          ) : null}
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
          {ok ? <Findings w={ok} vocab={vocab} onNext={() => setStep(5)} /> : null}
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
          {ok ? (
            <NextStep
              w={ok}
              ecgId={ecgId}
              explain={vocab?.explain?.next_step}
            />
          ) : null}
        </Section>
      </main>
    </div>
  );
}

// ---------------------------------------------------------------------------

function MarkerStrip({
  markers,
  explain,
}: {
  markers: NonNullable<Workup["markers"]>;
  explain?: ExplainEntry;
}) {
  return (
    <div className="mt-5">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-[13px] font-medium text-ink">
          All 12 markers, against the training recordings
        </span>
        {/* Without this the bars read as a verdict per marker, which is the
            misreading this platform most needs to avoid. The tooltip carries
            "unusual is not abnormal" in full. */}
        <span className="text-[11px] text-faint">
          percentile
          <Explain entry={explain} label="percentile" />
        </span>
      </div>
      <div className="mt-3 grid grid-cols-1 gap-x-5 gap-y-3 sm:grid-cols-2">
        {markers.map((m) => (
          <div key={m.marker}>
            <div className="flex items-baseline justify-between gap-2 text-[12px]">
              {/* Plain name leads; the code stays, because it is what the
                  panel file and the QUBO artifacts actually call it. */}
              <span className="text-ink">
                {m.plain?.known ? m.plain.plain_name : m.marker}
              </span>
              <span className="num shrink-0 text-muted">
                p{m.train_percentile.toFixed(0)}
              </span>
            </div>
            <div className="relative mt-1 h-1.5 rounded-full bg-rule">
              <div
                className="absolute top-0 h-1.5 w-1 rounded-full bg-teal"
                style={{ left: `${Math.min(99, m.train_percentile)}%` }}
              />
            </div>
            <div className="num mt-0.5 text-[11px] text-faint">{m.marker}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Findings({
  w,
  vocab,
  onNext,
}: {
  w: Workup;
  vocab: Vocabulary | null;
  onNext: () => void;
}) {
  const ex = vocab?.explain;
  const norm = w.conditions?.rows.find((r) => r.condition === "NORM");
  const others = w.conditions?.rows.filter((r) => r.condition !== "NORM") ?? [];

  return (
    <div>
      {/* Layer 1: the sentence, before any number. Wording comes from the
          backend so the :3000 and :3001 screens cannot say different things. */}
      <Headline w={w} />

      {/* Layer 2: which markers moved it, in words. */}
      {w.markers ? (
        <Signals markers={w.markers} explain={ex?.occlusion} />
      ) : null}

      {/* The classical / quantum split. */}
      {vocab ? (
        <div className="mt-5">
          <Pipeline data={vocab.pipeline} />
        </div>
      ) : null}

      {/* Layer 3: the numbers, for whoever probes. Kept on the page rather
          than behind a toggle -- a judge who wants them should not have to
          find a control, and hiding them is how the tier bug survived. */}
      <div className="mt-6 mb-1 text-[13px] font-medium text-ink">
        The numbers behind that
      </div>
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <Stat
          label={<>Chance abnormal<Explain entry={ex?.p_abnormal} /></>}
          value={pct(w.p_abnormal)}
        />
        <Stat
          label={<>Clinical reading<Explain entry={ex?.clinical_tier} /></>}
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
          hint={`sealed tier '${w.sealed_tier}'`}
        />
        <Stat
          label={<>Confidence<Explain entry={ex?.confidence} /></>}
          value={num(w.confidence, 3)}
        />
        <Stat
          label={<>Decision<Explain entry={ex?.decision} /></>}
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
        </div>
      ) : null}

      {/* Same recording, quantum model vs ordinary ML. Prominent on purpose. */}
      {w.model_comparison ? (
        <ModelCompare data={w.model_comparison} explain={ex?.model_comparison} />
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
            Diagnostic groups
            <Explain entry={ex?.superclass} />
          </div>
          {ex?.superclass ? (
            <p className="mt-1 text-[12px] leading-relaxed text-muted">
              {ex.superclass.layman}
            </p>
          ) : null}
          <div className="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-2">
            {others.map((r) => (
              <Gauge key={r.condition} row={r} />
            ))}
          </div>
        </div>
      ) : null}

      {/* The quantum kernel: one line of what ran, then the diagnostics graph. */}
      {w.conditions ? (
        <div className="mt-5">
          <div className="num text-[13px] font-medium text-ink">
            Quantum kernel — {w.conditions.circuit_evaluations} statevector
            simulation
            {w.conditions.circuit_evaluations === 1 ? "" : "s"}, 12 qubits,{" "}
            {w.timings_ms?.quantum_kernel_and_heads?.toFixed(1) ?? "—"} ms
          </div>
          <p className="mt-1 text-[12px] font-medium text-amber">
            {w.conditions.simulator_disclosure}
          </p>
          <QuantumViz />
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
        </div>
      </div>

      <button
        onClick={onNext}
        className="mt-4 rounded bg-teal px-4 py-1.5 text-[14px] font-medium text-white"
      >
        Next step
      </button>
    </div>
  );
}

function NextStep({
  w,
  ecgId,
  explain,
}: {
  w: Workup;
  ecgId: string;
  explain?: ExplainEntry;
}) {
  const e = w.escalation;
  const groups = w.condition_next_steps?.groups ?? [];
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
      <div className="mb-1 text-[13px] font-medium text-ink">
        Where this recording goes
        <Explain entry={explain} label="next step" />
      </div>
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
      </div>

      {/* The diagnostic groups the model scored, ranked for this recording.
          NOT a diagnosis and NOT a test to order -- the ranking says where a
          clinician would look first, nothing more. */}
      {groups.length ? (
        <div className="mt-4">
          <div className="text-[13px] font-medium text-ink">
            What the model would have a clinician look at first
          </div>
          <div className="mt-2 space-y-1.5">
            {groups.map((g) => (
              <div
                key={g.group}
                className="flex items-baseline gap-3 rounded border border-rule bg-white px-3 py-2"
              >
                <span className="w-12 shrink-0 text-[13px] font-semibold text-ink">
                  {g.group}
                </span>
                <span className="num w-14 shrink-0 text-[13px] text-ink">
                  {pct(g.p_present)}
                </span>
                <span className="flex-1 text-[12px] text-muted">{g.means}</span>
                <span className="num shrink-0 text-[11px] text-faint">
                  AUROC {num(g.auroc)}
                </span>
              </div>
            ))}
          </div>
          <p className="mt-2 text-[12px] leading-relaxed text-muted">
            {w.condition_next_steps?.caveat}
          </p>
        </div>
      ) : null}

      {ecgId ? (
        <Link
          href={`/report/${ecgId}`}
          className="mt-4 inline-flex items-center gap-1.5 rounded bg-teal px-4 py-1.5 text-[14px] font-medium text-white"
        >
          <FileText className="h-4 w-4" /> Open report
        </Link>
      ) : (
        <p className="mt-4 text-[12px] text-muted">
          Reports are available for recordings identified by an ecg_id.
        </p>
      )}
    </div>
  );
}
