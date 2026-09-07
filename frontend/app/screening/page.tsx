"use client";
/**
 * The screening workflow, in three views. This is the demo.
 *
 * It runs entirely from artifacts/cohort/ptbxl_screening.json — one fetch, no
 * model, no simulator, no second request. Every probability in it was produced
 * by the fold that held that patient out, during the measured run. Nothing on
 * this screen is computed by a model at view time, so nothing on it can fail
 * on stage.
 *
 * The cohort is drawn at the sealed 0.20 prevalence rather than PTB-XL's own
 * 0.584, because a worklist at 58% prevalence is not a screening worklist.
 * That is stated on the screen, not buried — see the amber panel in view 1.
 */
import { useMemo, useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import { PageHead } from "@/components/Controls";
import LinkBadge from "@/components/LinkBadge";
import Plain, { PlainLine } from "@/components/Plain";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import type { CohortPatient, ScreeningCohort } from "@/lib/types";

type View = "worklist" | "patient" | "reveal";

const VIEWS: { id: View; label: string }[] = [
  { id: "worklist", label: "1 · Worklist" },
  { id: "patient", label: "2 · Patient" },
  { id: "reveal", label: "3 · The Reveal" },
];

/** One lead II trace, drawn as an SVG polyline. No library, no network. */
function EcgTrace({ mv, height = 110 }: { mv: number[]; height?: number }) {
  const width = 640;
  const lo = Math.min(...mv);
  const hi = Math.max(...mv);
  const span = hi - lo || 1;
  const points = mv
    .map((v, i) => {
      const x = (i / (mv.length - 1)) * width;
      const y = height - ((v - lo) / span) * (height - 8) - 4;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="w-full rounded-md border border-slate-200 bg-rose-50/40"
      role="img"
      aria-label="Lead II electrocardiogram"
    >
      <polyline points={points} fill="none" stroke="#9f1239" strokeWidth="1.2" />
    </svg>
  );
}

function TierPill({ tier }: { tier: "low" | "medium" | "high" }) {
  const style =
    tier === "high"
      ? "bg-red-100 text-red-900"
      : tier === "medium"
        ? "bg-amber-100 text-amber-900"
        : "bg-emerald-100 text-emerald-900";
  const word = tier === "high" ? "High concern" : tier === "medium" ? "Indeterminate" : "Low concern";
  return <span className={`rounded px-1.5 py-0.5 text-[11px] ${style}`}>{word}</span>;
}

export default function ScreeningPage() {
  const call = useApi<ScreeningCohort>("/screening/cohort");
  const [view, setView] = useState<View>("worklist");
  const [capacity, setCapacity] = useState(20);
  const [picked, setPicked] = useState<Set<number>>(new Set());
  const [focus, setFocus] = useState<number | null>(null);

  const toggle = (ecgId: number) =>
    setPicked((prev) => {
      const next = new Set(prev);
      if (next.has(ecgId)) next.delete(ecgId);
      else next.add(ecgId);
      return next;
    });

  return (
    <>
      <PageHead
        title="Screening"
        subtitle="A clinic's morning: rank everyone, review the ones you can, and find out afterwards who you missed."
        // Arm C only: the cohort is a PTB-XL slice, so a switcher here would
        // offer arms this screen cannot show.
        arms={false}
        strapline={
          call.state === "ready"
            ? `Arm ${call.data.arm} · ${call.data.dataset} · ${call.data.n_patients} held-out patients · ${call.data.model} · stored, not computed`
            : undefined
        }
      />
      <LinkBadge n={1} />

      <div className="mb-5 flex gap-1 rounded-lg border border-slate-200 bg-white p-1">
        {VIEWS.map((v) => (
          <button
            key={v.id}
            onClick={() => setView(v.id)}
            className={`rounded-md px-3 py-1.5 text-xs transition ${
              view === v.id ? "bg-slate-900 text-white" : "text-slate-600 hover:bg-slate-100"
            }`}
          >
            {v.label}
          </button>
        ))}
      </div>

      <Resolve call={call}>
        {(c) => (
          <Body
            c={c}
            view={view}
            capacity={capacity}
            setCapacity={setCapacity}
            picked={picked}
            toggle={toggle}
            focus={focus}
            setFocus={(id) => {
              setFocus(id);
              setView("patient");
            }}
          />
        )}
      </Resolve>
    </>
  );
}

function Body({
  c, view, capacity, setCapacity, picked, toggle, focus, setFocus,
}: {
  c: ScreeningCohort;
  view: View;
  capacity: number;
  setCapacity: (n: number) => void;
  picked: Set<number>;
  toggle: (id: number) => void;
  focus: number | null;
  setFocus: (id: number) => void;
}) {
  const byId = useMemo(() => {
    const m = new Map<number, CohortPatient>();
    c.patients.forEach((p) => m.set(p.ecg_id, p));
    return m;
  }, [c]);

  // The worklist is the platform's own ordering, taken from the artifact
  // rather than re-sorted here — so the screen and the stored Reveal counts
  // can never rank patients differently.
  const ranked = c.orderings.by_model.map((id) => byId.get(id)!).filter(Boolean);
  const declined = c.patients.filter((p) => !p.answered);
  const reviewed = ranked.slice(0, capacity);
  const deferred = ranked.slice(capacity);

  // Expected, not actual: the sum of calibrated probabilities. Ground truth
  // stays sealed until view 3, so view 1 never shows a number it could not
  // have known on the morning.
  const expected = (rows: CohortPatient[]) =>
    rows.reduce((s, p) => s + p.p_abnormal, 0);

  const hits = (order: number[], k: number) =>
    order.slice(0, k).filter((id) => byId.get(id)?.truth_abnormal).length;

  if (view === "worklist") {
    return (
      <>
        <Card
          title="Your clinic can review this many today"
          subtitle="Everything below re-ranks and re-counts as you move it."
        >
          <div className="flex items-center gap-4">
            <input
              type="range"
              min={5}
              max={50}
              value={capacity}
              onChange={(e) => setCapacity(Number(e.target.value))}
              className="w-64"
            />
            <span className="text-2xl font-semibold tabular-nums">{capacity}</span>
            <span className="text-xs text-slate-500">
              of {c.n_patients} people on the list
            </span>
          </div>

          <div className="mt-4 space-y-1.5 rounded-md bg-slate-100 p-3">
            <PlainLine>
              Of the <strong>{capacity}</strong> you review, about{" "}
              <strong>{Math.round(expected(reviewed))}</strong> will have something.
            </PlainLine>
            <PlainLine>
              Of the <strong>{deferred.length}</strong> you do not, about{" "}
              <strong>{Math.round(expected(deferred))}</strong> will be missed.
            </PlainLine>
            <p className="pt-1 text-xs text-slate-500">
              Expected counts, from the calibrated probabilities — what the system
              believed that morning. What actually happened is view 3.
            </p>
          </div>
        </Card>

        <Card
          title="Worklist"
          subtitle="Ranked by the platform. Tick the ones you would refer — view 3 scores your picks against ours."
        >
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="py-2 pr-2">Refer</th>
                  <th className="py-2 pr-2">#</th>
                  <th className="py-2 pr-2">Record</th>
                  <th className="py-2 pr-2">Age</th>
                  <th className="py-2 pr-2">Sex</th>
                  <th className="py-2 pr-2">Risk</th>
                  <th className="py-2 pr-2">Band</th>
                  <th className="py-2 pr-2" />
                </tr>
              </thead>
              <tbody>
                {ranked.map((p, i) => (
                  <tr
                    key={p.ecg_id}
                    className={`border-t border-slate-100 ${
                      i < capacity ? "bg-slate-50" : ""
                    }`}
                  >
                    <td className="py-1.5 pr-2">
                      <input
                        type="checkbox"
                        checked={picked.has(p.ecg_id)}
                        onChange={() => toggle(p.ecg_id)}
                        aria-label={`refer record ${p.ecg_id}`}
                      />
                    </td>
                    <td className="py-1.5 pr-2 tabular-nums text-slate-400">{i + 1}</td>
                    <td className="py-1.5 pr-2 tabular-nums">{p.ecg_id}</td>
                    <td className="py-1.5 pr-2 tabular-nums">{p.age ?? "—"}</td>
                    <td className="py-1.5 pr-2 text-slate-600">{p.sex}</td>
                    <td className="py-1.5 pr-2 tabular-nums font-medium">
                      {(p.p_abnormal * 100).toFixed(0)}%
                    </td>
                    <td className="py-1.5 pr-2">
                      <TierPill tier={p.clinical_tier} />
                    </td>
                    <td className="py-1.5 pr-2">
                      <button
                        onClick={() => setFocus(p.ecg_id)}
                        className="text-xs text-slate-500 underline"
                      >
                        open
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card
          title={`System declines to answer — ${declined.length} people`}
          subtitle="Not an error, and not a low score. On these recordings the model sits too close to the fence to call it, so it declines rather than putting a number on them."
        >
          <PlainLine>
            In screening a confident wrong answer is worse than no answer, because
            false reassurance sends someone home. These {declined.length} go to a
            clinician unranked.
          </PlainLine>
          <p className="mt-2 text-xs leading-relaxed text-slate-500">
            To be exact about what is measured: the rule is distance from the
            decision boundary, {c.abstention.confidence}. It says the model is
            unsure, not that the patient is unlike anything it has seen — those
            are different things and only the first one is what we compute.
          </p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {declined.map((p) => (
              <button
                key={p.ecg_id}
                onClick={() => setFocus(p.ecg_id)}
                className="rounded border border-dashed border-slate-300 bg-white px-2 py-1 text-xs tabular-nums text-slate-500 hover:border-slate-400"
              >
                {p.ecg_id}
              </button>
            ))}
          </div>
          <p className="mt-3 text-xs text-slate-500">
            The cut is the sealed one: answer the most confident{" "}
            {(c.abstention.sealed_target_coverage * 100).toFixed(0)}% by{" "}
            {c.abstention.confidence}, with the threshold fitted on the calibration
            split only.
          </p>
        </Card>

        <Card title="What this cohort is, and is not">
          <div className="rounded-md bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
            {c.cohort_construction.statement}
          </div>
          <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-3">
            <Plain
              kind="prevalence"
              value={c.cohort_construction.prevalence}
              hint={`Drawn at the sealed prevalence; PTB-XL's own is ${(c.cohort_construction.source_prevalence * 100).toFixed(1)}%.`}
            />
            <Plain
              kind="auroc"
              value={c.model_auroc}
              hint={`${c.model}, pooled over five folds.`}
            />
            <Plain
              kind="coverage"
              value={c.abstention.achieved_coverage_full_test_set}
              hint="Measured on the full held-out set, not on this cohort."
            />
          </div>
          <p className="mt-3 text-xs leading-relaxed text-slate-500">
            {c.honesty.not_the_best_model}
          </p>
          <p className="mt-1.5 text-xs leading-relaxed text-slate-500">
            {c.honesty.not_a_screening_population}
          </p>
        </Card>
      </>
    );
  }

  if (view === "patient") {
    const p = byId.get(focus ?? ranked[0]?.ecg_id ?? c.patients[0].ecg_id);
    if (!p) return <Card title="No patient selected"><p className="text-sm text-slate-500">Pick someone from the worklist.</p></Card>;
    const modelRank = c.orderings.by_model_including_declined.indexOf(p.ecg_id) + 1;
    const ageRank = c.orderings.by_age.indexOf(p.ecg_id) + 1;
    return <PatientCard c={c} p={p} modelRank={modelRank} ageRank={ageRank} />;
  }

  // ---- view 3, the Reveal
  const yourPicks = [...picked];
  const truthInCohort = c.patients.filter((x) => x.truth_abnormal).length;
  const rows = [
    yourPicks.length
      ? {
          who: `You referred ${yourPicks.length}`,
          n: yourPicks.length,
          found: yourPicks.filter((id) => byId.get(id)?.truth_abnormal).length,
          tone: "bg-slate-900",
        }
      : null,
    {
      who: `The platform's ${capacity}`,
      n: capacity,
      found: hits(c.orderings.by_model, capacity),
      tone: "bg-emerald-600",
    },
    {
      who: `Picking by age alone, ${capacity}`,
      n: capacity,
      found: hits(c.orderings.by_age, capacity),
      tone: "bg-amber-500",
    },
    {
      who: `Picking at random, ${capacity}`,
      n: capacity,
      found: hits(c.orderings.random, capacity),
      tone: "bg-slate-400",
    },
  ].filter(Boolean) as { who: string; n: number; found: number; tone: string }[];

  const max = Math.max(...rows.map((r) => r.found), 1);

  return (
    <>
      <Card
        title="What those patients actually had"
        subtitle="Held-out records, real cardiologist labels. Nothing here was chosen after seeing the answer."
      >
        {!yourPicks.length && (
          <p className="mb-4 rounded-md bg-slate-100 p-3 text-xs text-slate-600">
            Go back to the worklist and tick the people you would refer. Your row
            appears here beside ours.
          </p>
        )}
        <div className="space-y-3">
          {rows.map((r) => (
            <div key={r.who}>
              <div className="flex items-baseline justify-between text-sm">
                <span className="text-slate-700">{r.who}</span>
                <span className="tabular-nums font-semibold">
                  {r.found} had something
                </span>
              </div>
              <div className="mt-1 h-3 w-full rounded bg-slate-100">
                <div
                  className={`h-3 rounded ${r.tone}`}
                  style={{ width: `${(r.found / max) * 100}%` }}
                />
              </div>
            </div>
          ))}
        </div>
        <p className="mt-4 text-xs text-slate-500">
          {truthInCohort} of the {c.n_patients} people on the list really did have
          something. Reviewing all {c.n_patients} would find all {truthInCohort} —
          the question is what you find when you can only review {capacity}.
        </p>
      </Card>

      <Card title="Two things this comparison would hide if we let it">
        <ul className="space-y-2 text-sm text-slate-700">
          <li>
            <strong>Abstention is not doing the work.</strong> The platform skips
            the {c.abstention.n_declined_in_cohort} patients it declines to score.
            Ranking them anyway finds{" "}
            {hits(c.orderings.by_model_including_declined, capacity)} instead of{" "}
            {hits(c.orderings.by_model, capacity)} — the refusals sit near 50%, so
            they were never in the top {capacity} to begin with.
          </li>
          <li>
            <strong>The list is not a population.</strong>{" "}
            {c.honesty.not_a_screening_population}
          </li>
        </ul>
      </Card>

      <Card title="The same result, in the units a reviewer will ask for">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <Plain
            kind="ppv"
            value={hits(c.orderings.by_model, capacity) / capacity}
            hint={`Among the ${capacity} the platform refers, in this cohort.`}
          />
          <Plain
            kind="ppv"
            value={hits(c.orderings.random, capacity) / capacity}
            hint="Among the same number picked at random."
          />
          <Plain
            kind="prevalence"
            value={c.cohort_construction.prevalence}
            hint="What random picking is worth, by construction."
          />
        </div>
      </Card>
    </>
  );
}

function PatientCard({
  c, p, modelRank, ageRank,
}: {
  c: ScreeningCohort;
  p: CohortPatient;
  modelRank: number;
  ageRank: number;
}) {
  const [revealed, setRevealed] = useState(false);
  const action = !p.answered
    ? "Send to a clinician unranked — the system declines to score this recording."
    : p.clinical_tier === "high"
      ? "Refer."
      : p.clinical_tier === "medium"
        ? "Routine follow-up; this one sits between the sealed cuts."
        : "Routine. No action indicated by this reading alone.";

  return (
    <>
      <Card
        title={`Record ${p.ecg_id}`}
        subtitle={`${p.age ?? "age unknown"} · ${p.sex} · held out by fold ${p.fold}, which is where this probability came from`}
      >
        {p.trace_mv ? (
          <EcgTrace mv={p.trace_mv} />
        ) : (
          <p className="text-xs text-slate-500">Trace not loaded on this route.</p>
        )}
        <p className="mt-2 text-[11px] text-slate-400">
          Lead {c.trace.lead}, {c.trace.n_points} points in {c.trace.units} from the{" "}
          {c.trace.source_hz} Hz record. {c.trace.note}
        </p>

        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat
            label="Risk"
            value={p.answered ? `${(p.p_abnormal * 100).toFixed(0)}%` : "—"}
            hint={p.answered ? "P(abnormal)" : "declined"}
          />
          <Stat
            label="Clinical band"
            value={p.clinical_tier === "high" ? "High concern" : p.clinical_tier === "medium" ? "Indeterminate" : "Low concern"}
            hint={`cuts ${c.risk_tiers.low} / ${c.risk_tiers.high} on P(abnormal)`}
          />
          <Stat
            label="Sealed tier"
            value={p.sealed_tier}
            hint={`on P(${c.orientation.positive_class}) — reconciles with calibration.json`}
          />
          <Stat
            label="Decision"
            value={p.answered ? "Answer" : "Decline"}
            hint={`confidence ${p.confidence.toFixed(3)} vs ${c.abstention.threshold.toFixed(3)}`}
          />
        </div>

        <div className="mt-4 rounded-md bg-slate-100 p-3 text-sm text-slate-700">
          {action}
        </div>
        <p className="mt-2 text-xs leading-relaxed text-slate-500">
          {c.orientation.note} The sealed tier and the clinical band are reported
          separately on purpose: they are cuts on opposite classes, and collapsing
          them is how this platform once labelled its healthiest patients &ldquo;High
          risk&rdquo;.
        </p>
      </Card>

      <Card
        title="Is it just reading age?"
        subtitle="The honest control. Both rankings are over the same 200 people."
      >
        <div className="grid grid-cols-2 gap-3">
          <Stat label="Rank by the platform" value={`#${modelRank}`} hint={`of ${c.n_patients}`} />
          <Stat label="Rank by age alone" value={`#${ageRank}`} hint={`of ${c.n_patients}`} />
        </div>
        <p className="mt-3 text-xs leading-relaxed text-slate-500">
          Age is a real risk factor, so the two often agree. Where they disagree is
          where the panel is contributing something age does not. We measured this
          properly on the lead-time question and it came back a null — see the
          Limitations screen.
        </p>
      </Card>

      <Card title="What this patient actually had">
        {revealed ? (
          <>
            <div className="text-sm">
              <span className="font-semibold">
                {p.truth_abnormal ? "Abnormal" : "Normal"}
              </span>{" "}
              — cardiologist superclasses:{" "}
              <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">
                {p.superclasses}
              </code>
            </div>
            <p className="mt-2 text-xs text-slate-500">
              One patient proves nothing either way. The count over the whole list
              is view 3.
            </p>
          </>
        ) : (
          <button
            onClick={() => setRevealed(true)}
            className="rounded-md bg-slate-900 px-3 py-1.5 text-xs text-white"
          >
            Show the answer for this patient
          </button>
        )}
      </Card>
    </>
  );
}
