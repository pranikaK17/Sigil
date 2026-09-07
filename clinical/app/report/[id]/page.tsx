"use client";

/**
 * The printable report for one recording.
 *
 * NO SERVER-SIDE SESSION AND NO DATABASE. The workup is deterministic, so this
 * page re-runs it for a known ecg_id rather than storing what the workspace
 * computed. An upload cannot be reproduced from a URL and the workspace says
 * so instead of offering a link that would return a different patient.
 *
 * The "Basis and limitations" block at the bottom is NOT collapsible and is
 * not behind a link. This page is the artifact that leaves the building.
 */

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { Printer } from "lucide-react";

import { apiUrl } from "@/lib/api";
import type { Workup, WorkupResponse } from "@/lib/types";
import { Chip, num, pct } from "@/components/Ui";

export default function Report({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const [result, setResult] = useState<WorkupResponse | null>(null);

  useEffect(() => {
    fetch(apiUrl("/clinical/workup", { ecg_id: id }), { method: "POST" })
      .then((r) => r.json())
      .then(setResult)
      .catch(() =>
        setResult({ ready: false, refused: "could not reach the API" }),
      );
  }, [id]);

  if (!result) {
    return <div className="p-8 text-[13px] text-muted">Reproducing the workup…</div>;
  }
  if (!result.ready) {
    return (
      <div className="mx-auto max-w-[760px] p-8">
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
  const norm = w.conditions?.rows.find((r) => r.condition === "NORM");

  return (
    <div className="mx-auto max-w-[760px] px-6 py-8">
      <div className="no-print mb-6 flex items-center justify-between">
        <Link href="/" className="text-[13px] text-teal underline">
          ← Back to the workup
        </Link>
        <button
          onClick={() => window.print()}
          className="inline-flex items-center gap-1.5 rounded border border-rule px-3 py-1 text-[13px] text-muted hover:border-teal hover:text-teal"
        >
          <Printer className="h-4 w-4" /> Print
        </button>
      </div>

      <header className="border-b-2 border-ink pb-3">
        <div className="text-lg font-semibold text-ink">
          Egreen Quanta — ECG workup report
        </div>
        <div className="num mt-1 text-[13px] text-muted">
          Recording {id} · arm C (PTB-XL) · model {w.model} · scored by fold{" "}
          {w.routing.folds_used.join(", ")}
        </div>
        <div className="mt-2 rounded bg-amber-soft px-3 py-1.5 text-[12px] font-medium text-amber">
          Research prototype. Not a medical device, not a diagnosis, and not a
          claim of detecting anything sooner than a clinician would.
        </div>
      </header>

      {/* Intake */}
      <section className="mt-5">
        <h2 className="text-[13px] font-semibold uppercase tracking-wide text-muted">
          Patient
        </h2>
        <table className="num mt-2 w-full text-[13px]">
          <tbody>
            {(w.intake_echo?.fields ?? []).map((f) => (
              <tr key={f.field} className="border-b border-rule">
                <td className="py-1 text-muted">{f.field}</td>
                <td className="py-1 text-ink">{f.value ?? "—"}</td>
                <td className="py-1 text-right">
                  <Chip>recorded · not scored</Chip>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-2 text-[12px] text-muted">{w.intake_echo?.statement}</p>
      </section>

      {/* Findings */}
      <section className="mt-6">
        <h2 className="text-[13px] font-semibold uppercase tracking-wide text-muted">
          Findings
        </h2>
        <div className="num mt-2 text-[15px] text-ink">
          P(abnormal) <strong>{pct(w.p_abnormal)}</strong> · clinical reading{" "}
          <strong>{w.clinical_tier.replace("_", " ")}</strong> · decision{" "}
          <strong>{w.decision}</strong>
        </div>
        <p className="mt-1 text-[12px] text-muted">
          The raw model output is P(normal) = {num(w.p_norm)}; on this arm the
          positive class is NORM, the healthy class. The sealed tier{" "}
          &lsquo;{w.sealed_tier}&rsquo; is a cut on P(normal) and is reported
          alongside the clinical reading rather than in place of it.
        </p>

        <table className="num mt-3 w-full text-[13px]">
          <thead>
            <tr className="border-b border-ink text-left text-muted">
              <th className="py-1 font-medium">Condition</th>
              <th className="py-1 font-medium">P(present)</th>
              <th className="py-1 font-medium">AUROC [95% CI]</th>
              <th className="py-1 font-medium">Basis</th>
            </tr>
          </thead>
          <tbody>
            {(w.conditions?.rows ?? []).map((r) => (
              <tr key={r.condition} className="border-b border-rule">
                <td className="py-1 text-ink">
                  {r.condition}
                  {r.condition === "NORM" ? (
                    <span className="ml-1 text-[11px] text-muted">
                      (high = reassuring)
                    </span>
                  ) : null}
                </td>
                <td className="py-1">{pct(r.p_present)}</td>
                <td className="py-1">
                  {num(r.auroc)} [{num(r.auroc_lo)}, {num(r.auroc_hi)}]
                </td>
                <td className="py-1 text-[12px]">
                  {r.sealed ? "sealed task" : "not sealed"}
                  {r.weakest_head ? " · weakest head" : ""}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-2 text-[12px] text-muted">
          {w.conditions?.reporting_rule}
        </p>
      </section>

      {/* Next step */}
      {w.escalation ? (
        <section className="mt-6">
          <h2 className="text-[13px] font-semibold uppercase tracking-wide text-muted">
            Next step
          </h2>
          <p className="mt-2 text-[13px] text-ink">
            Resolved at rung {w.escalation.rung_reached} (
            {w.escalation.rung_name}). {w.escalation.why}
          </p>
          <p className="mt-2 text-[12px] text-muted">
            {w.escalation.the_null.statement}
          </p>
        </section>
      ) : null}

      {/* The block that does not collapse */}
      <section className="mt-8 border-t-2 border-ink pt-4">
        <h2 className="text-[13px] font-semibold uppercase tracking-wide text-ink">
          Basis and limitations
        </h2>
        <ul className="mt-2 space-y-1.5 text-[12px] leading-relaxed text-muted">
          <li>
            <strong className="text-ink">What was measured.</strong> 120
            features from a single 10-second, 12-lead, 100 Hz recording, reduced
            to a 12-marker panel chosen by QUBO on training folds only, then
            scored through a 12-qubit projected quantum kernel —{" "}
            {w.conditions?.circuit_evaluations ?? 1} statevector simulation.
          </li>
          <li>
            <strong className="text-ink">Simulated, not quantum hardware.</strong>{" "}
            {w.conditions?.simulator_disclosure ??
              "Simulated exactly with qiskit.quantum_info.Statevector. Not run on quantum hardware."}
          </li>
          <li>
            <strong className="text-ink">One head is sealed; four are not.</strong>{" "}
            NORM is the task named in <code>commitment/protocol.yaml</code>. MI,
            STTC, CD and HYP are a secondary analysis in no pre-registration and
            no addendum.
          </li>
          <li>
            <strong className="text-ink">A classical model does better.</strong>{" "}
            <code>pca12_rbf_svm</code> reaches 0.8314 against the quantum arm&apos;s
            0.8089 on the sealed task, and beats it on all five conditions. This
            is not a quantum-advantage result and is not reported as one.
          </li>
          <li>
            <strong className="text-ink">
              The probabilities are independent.
            </strong>{" "}
            They do not sum to 1. A large minority of PTB-XL recordings carry
            more than one diagnostic superclass.
          </li>
          <li>
            <strong className="text-ink">
              No claim of detecting anything sooner.
            </strong>{" "}
            The lead-time analysis on this dataset is explained by age: the
            model separates future converters from the stable, and so does age
            alone, better. That word is banned from this application&apos;s
            copy and a test enforces it.
          </li>
          <li>
            <strong className="text-ink">The intake was not used.</strong> Every
            field in the patient table above is recorded for the reader, not
            read by the model.
          </li>
        </ul>
      </section>
    </div>
  );
}
