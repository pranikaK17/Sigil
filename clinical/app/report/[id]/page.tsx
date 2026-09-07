"use client";

/**
 * The printable report for one recording.
 *
 * NO SERVER-SIDE SESSION AND NO DATABASE. The workup is deterministic, so this
 * page re-runs it for a known ecg_id rather than storing what the workspace
 * computed. An upload cannot be reproduced from a URL.
 *
 * SAVE TO DEVICE. The "Save" button writes the report to this browser's
 * localStorage -- per-device, never sent anywhere, and the only place anything
 * is stored. A short list of what has been saved sits at the bottom. Wrapped
 * in try/catch: a private window or blocked storage just hides the feature.
 *
 * The methods-and-limits block at the bottom is not collapsible. This page is
 * the artifact that leaves the building, and the one place the lead-time null
 * still ships in full.
 */

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Check, Printer, Save } from "lucide-react";

import { apiUrl } from "@/lib/api";
import type { Workup, WorkupResponse } from "@/lib/types";
import { num, pct } from "@/components/Ui";

const STORE_KEY = "sigil.reports";

type Saved = {
  id: string;
  savedAt: string;
  p_abnormal: number;
  clinical_tier: string;
  decision: string;
};

function readSaved(): Saved[] {
  try {
    return JSON.parse(localStorage.getItem(STORE_KEY) || "[]");
  } catch {
    return [];
  }
}

export default function Report({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const [result, setResult] = useState<WorkupResponse | null>(null);
  const [saved, setSaved] = useState<Saved[]>([]);
  const [justSaved, setJustSaved] = useState(false);

  useEffect(() => {
    fetch(apiUrl("/clinical/workup", { ecg_id: id }), { method: "POST" })
      .then((r) => r.json())
      .then(setResult)
      .catch(() =>
        setResult({ ready: false, refused: "could not reach the API" }),
      );
    setSaved(readSaved());
  }, [id]);

  const save = useCallback(() => {
    if (!result?.ready) return;
    const w = result as Workup;
    try {
      const entry: Saved = {
        id,
        savedAt: new Date().toISOString(),
        p_abnormal: w.p_abnormal,
        clinical_tier: w.clinical_tier,
        decision: w.decision,
      };
      localStorage.setItem(`${STORE_KEY}.${id}`, JSON.stringify(w));
      const next = [entry, ...readSaved().filter((s) => s.id !== id)].slice(0, 20);
      localStorage.setItem(STORE_KEY, JSON.stringify(next));
      setSaved(next);
      setJustSaved(true);
      setTimeout(() => setJustSaved(false), 2000);
    } catch {
      /* storage blocked -- the button just does nothing */
    }
  }, [id, result]);

  if (!result) {
    return <div className="p-8 text-[13px] text-muted">Reproducing the workup…</div>;
  }
  if (!result.ready) {
    return (
      <div className="mx-auto max-w-[720px] p-8">
        <h1 className="text-lg font-semibold text-ink">
          This report cannot be produced.
        </h1>
        <p className="mt-2 text-[13px] text-muted">
          {result.refused ?? result.needs}
        </p>
        <Link href="/" className="mt-4 inline-block text-[13px] text-teal underline">
          Back to the workup
        </Link>
      </div>
    );
  }

  const w = result as Workup;
  const groups = (w.conditions?.rows ?? []).filter((r) => r.condition !== "NORM");
  const norm = w.conditions?.rows.find((r) => r.condition === "NORM");
  const compare = w.model_comparison;
  const best = compare?.rows.find((r) => r.name === compare.best_auroc_model);
  const quantum = compare?.rows.find((r) => r.family === "quantum");

  return (
    <div className="mx-auto max-w-[720px] px-6 py-8">
      <div className="no-print mb-6 flex items-center justify-between">
        <Link href="/" className="text-[13px] text-teal underline">
          ← Back to the workup
        </Link>
        <div className="flex items-center gap-2">
          <button
            onClick={save}
            className="inline-flex items-center gap-1.5 rounded border border-rule px-3 py-1 text-[13px] text-muted hover:border-teal hover:text-teal"
          >
            {justSaved ? (
              <>
                <Check className="h-4 w-4 text-teal" /> Saved
              </>
            ) : (
              <>
                <Save className="h-4 w-4" /> Save to this device
              </>
            )}
          </button>
          <button
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded border border-rule px-3 py-1 text-[13px] text-muted hover:border-teal hover:text-teal"
          >
            <Printer className="h-4 w-4" /> Print
          </button>
        </div>
      </div>

      <header className="border-b-2 border-ink pb-3">
        <div className="text-lg font-semibold text-ink">
          Sigil — ECG workup report
        </div>
        <div className="num mt-1 text-[13px] text-muted">
          Recording {id} · PTB-XL · {w.model} · fold{" "}
          {w.routing.folds_used.join(", ")} · {new Date().toLocaleDateString()}
        </div>
        <div className="mt-2 text-[12px] text-muted">
          Research prototype. Not a medical device and not a diagnosis.
        </div>
      </header>

      {/* Patient */}
      <section className="mt-5">
        <h2 className="text-[12px] font-semibold uppercase tracking-wide text-muted">
          Patient
        </h2>
        <div className="num mt-1 text-[13px] text-ink">
          {(w.intake_echo?.fields ?? [])
            .map((f) => `${f.field} ${f.value ?? "—"}`)
            .join("  ·  ")}
        </div>
        <p className="mt-1 text-[11px] text-faint">
          Recorded for context. The model reads the waveform only.
        </p>
      </section>

      {/* Impression */}
      <section className="mt-5">
        <h2 className="text-[12px] font-semibold uppercase tracking-wide text-muted">
          Impression
        </h2>
        <div className="num mt-1 text-[15px] text-ink">
          Abnormal probability <strong>{pct(w.p_abnormal)}</strong> ·{" "}
          <strong>{w.clinical_tier.replace("_", " ")}</strong> · model{" "}
          <strong>{w.decision === "abstain" ? "declined" : "answered"}</strong>
        </div>
        {norm ? (
          <p className="mt-1 text-[12px] text-muted">
            P(normal) = {num(norm.p_present)} on the sealed task (AUROC{" "}
            {num(norm.auroc)} [{num(norm.auroc_lo)}, {num(norm.auroc_hi)}]).
          </p>
        ) : null}
      </section>

      {/* Diagnostic groups */}
      <section className="mt-5">
        <h2 className="text-[12px] font-semibold uppercase tracking-wide text-muted">
          Diagnostic groups — ranked, independent
        </h2>
        <table className="num mt-2 w-full text-[13px]">
          <thead>
            <tr className="border-b border-ink text-left text-muted">
              <th className="py-1 font-medium">Group</th>
              <th className="py-1 font-medium">P(present)</th>
              <th className="py-1 font-medium">AUROC [95% CI]</th>
            </tr>
          </thead>
          <tbody>
            {[...groups]
              .sort((a, b) => (b.p_present ?? 0) - (a.p_present ?? 0))
              .map((r) => (
                <tr key={r.condition} className="border-b border-rule">
                  <td className="py-1 text-ink">{r.condition}</td>
                  <td className="py-1">{pct(r.p_present)}</td>
                  <td className="py-1">
                    {num(r.auroc)} [{num(r.auroc_lo)}, {num(r.auroc_hi)}]
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
        <p className="mt-1 text-[11px] text-faint">
          Broad families of ECG finding, scored separately. They do not sum to
          100 and none is a diagnosis.
        </p>
      </section>

      {/* Disposition */}
      {w.escalation ? (
        <section className="mt-5">
          <h2 className="text-[12px] font-semibold uppercase tracking-wide text-muted">
            Disposition
          </h2>
          <p className="mt-1 text-[13px] text-ink">
            Resolved at rung {w.escalation.rung_reached} —{" "}
            {w.escalation.rung_name}. {w.escalation.why}
          </p>
        </section>
      ) : null}

      {/* Methods and limits — not collapsible */}
      <section className="mt-7 border-t-2 border-ink pt-3">
        <h2 className="text-[12px] font-semibold uppercase tracking-wide text-ink">
          Methods and limitations
        </h2>
        <p className="mt-2 text-[12px] leading-relaxed text-muted">
          120 features from one 10-second 12-lead 100 Hz recording, reduced to a
          12-marker panel (chosen by QUBO on training folds only) and scored
          through a 12-qubit projected quantum kernel —{" "}
          {w.conditions?.circuit_evaluations ?? 1} statevector simulation, not
          run on quantum hardware.
        </p>
        {compare && best && quantum ? (
          <p className="mt-1.5 text-[12px] leading-relaxed text-muted">
            A classical model does better: {best.name} reaches AUROC{" "}
            {num(best.auroc)} against the quantum model&apos;s{" "}
            {num(quantum.auroc)}. This is not a quantum-advantage result.
          </p>
        ) : null}
        <p className="mt-1.5 text-[12px] leading-relaxed text-muted">
          No claim of detecting anything sooner than a clinician would: the
          lead-time analysis on this dataset is explained by age (model 0.5643,
          age alone 0.6754), and is reported as a negative result.
        </p>
      </section>

      {/* Saved on this device */}
      {saved.length ? (
        <section className="no-print mt-7">
          <h2 className="text-[12px] font-semibold uppercase tracking-wide text-muted">
            Saved on this device ({saved.length})
          </h2>
          <ul className="mt-1.5 space-y-1 text-[12px]">
            {saved.map((s) => (
              <li key={s.id} className="flex items-baseline gap-3">
                <Link href={`/report/${s.id}`} className="num text-teal underline">
                  {s.id}
                </Link>
                <span className="num text-muted">
                  P(abn) {pct(s.p_abnormal)} · {s.clinical_tier.replace("_", " ")}
                </span>
                <span className="text-faint">
                  {new Date(s.savedAt).toLocaleString()}
                </span>
              </li>
            ))}
          </ul>
          <p className="mt-1 text-[11px] text-faint">
            Stored only in this browser. Nothing is sent anywhere.
          </p>
        </section>
      ) : null}
    </div>
  );
}
