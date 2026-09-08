"use client";
import { useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead, FoldPicker } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";
import type { Quantum } from "@/lib/types";

type Bandwidth = {
  candidates: number[];
  mean_auroc_by_c: Record<string, number>;
  per_fold_votes: Record<string, number>;
  selected_c: number;
  currently_used_c: number;
  matches_current: boolean;
  curve_is_flat: boolean;
  selection: string;
  note?: string;
};

type Scaling = {
  settings: { cost_note: string; n_patients: number };
  result: {
    measurements: {
      n_qubits: number;
      seconds: number;
      ms_per_patient: number;
      active_projection_dims: number;
    }[];
  };
};

type HwScore = {
  completed: boolean;
  reason?: string;
  backend?: string;
  job_ids?: string[];
  n_patients?: number;
  auroc_hardware?: number;
  auroc_hardware_lo?: number;
  auroc_hardware_hi?: number;
  auroc_simulated_same_rows?: number;
  auroc_difference?: number;
  mean_abs_probability_difference?: number;
  seconds?: number;
  qualifiers?: string[];
};

export default function QuantumPage() {
  const { arm, nFolds } = useArm();
  const [fold, setFold] = useState(0);
  const quantum = useApi<Quantum>(`/quantum/${fold}`, { arm });
  const bandwidth = useApi<Bandwidth>("/bandwidth", { arm });
  const scaling = useApi<Scaling>("/scaling", { arm });
  const hwScore = useApi<HwScore>("/hardware/score", { arm });

  return (
    <>
      <PageHead
        title="Quantum Engine"
        subtitle="Twelve markers encoded on twelve qubits — one circuit evaluation per patient."
      >
        <FoldPicker fold={fold} setFold={setFold} nFolds={nFolds} />
      </PageHead>
      <LinkBadge n={3} />

      <Resolve call={quantum}>
        {(q) => (
          <>
            <Card
              title="Scored on a real quantum processor"
              subtitle="Patients whose quantum features were measured on IBM hardware."
            >
              <Resolve call={hwScore}>
                {(h) =>
                  !h.completed ? (
                    <p className="text-sm text-slate-600">{h.reason ?? "Not computed yet."}</p>
                  ) : (
                    <>
                      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                        <Stat label="Device" value={h.backend ?? "—"} />
                        <Stat
                          label="Patients"
                          value={h.n_patients ?? "—"}
                          hint={`${h.job_ids?.length ?? 0} jobs`}
                        />
                        <Stat
                          label="AUROC, hardware"
                          value={h.auroc_hardware?.toFixed(4) ?? "—"}
                          hint={
                            h.auroc_hardware_lo != null
                              ? `[${h.auroc_hardware_lo.toFixed(4)}, ${h.auroc_hardware_hi!.toFixed(4)}]`
                              : ""
                          }
                        />
                        <Stat
                          label="AUROC, simulated"
                          value={h.auroc_simulated_same_rows?.toFixed(4) ?? "—"}
                          hint="same patients"
                        />
                      </div>

                      {/* The paired number. It is the one this sample size can
                          actually support, so it gets the emphasis. */}
                      <div className="mt-4 rounded-md border border-slate-200 bg-slate-50 p-3">
                        <div className="text-xs uppercase tracking-wide text-slate-500">
                          Mean per-patient probability difference
                        </div>
                        <div className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">
                          {h.mean_abs_probability_difference?.toFixed(4) ?? "—"}
                        </div>
                        <p className="mt-1 text-xs leading-relaxed text-slate-600">
                          Paired — the same patient scored both ways — so unlike the AUROC it is not
                          limited by the sample size. Measuring a patient on noisy hardware instead of
                          in simulation moves their predicted probability by this much.
                        </p>
                      </div>

                      <ul className="mt-4 space-y-1.5 rounded-md bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
                        {(h.qualifiers ?? []).map((line) => (
                          <li key={line}>· {line}</li>
                        ))}
                      </ul>
                    </>
                  )
                }
              </Resolve>
            </Card>

            <Card title="Circuit" subtitle={q.config.simulator}>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <Stat label="Qubits" value={q.config.n_qubits} hint="one per marker" />
                <Stat label="Bandwidth c" value={q.config.bandwidth} hint="encoding scale" />
                <Stat
                  label="Evaluations"
                  value={q.fold_stats ? Number(q.fold_stats.n_circuit_evaluations).toLocaleString() : "—"}
                  hint="one per patient, not per pair"
                />
                <Stat
                  label="Active dims"
                  value={q.fold_stats ? String(q.fold_stats.active_projection_dims) : "—"}
                  hint="of 36 projections"
                />
              </div>
              <dl className="mt-4 space-y-1.5 text-xs">
                <Row term="Encoding" value={q.config.encoding} />
                <Row term="Readout" value={q.config.readout} />
                <Row term="Kernel" value={q.config.kernel} />
                <Row term="Framework" value={q.config.framework} />
                <Row term="Fitted on" value={q.config.fitted_on} />
              </dl>
              <p className="mt-4 rounded-md bg-slate-100 p-3 text-xs leading-relaxed text-slate-600">
                The cost of this stage is linear in patients because each patient is
                encoded once and compared in projection space. The pairwise variant —
                one circuit per <em>pair</em> — needs 480× more circuit evaluations on the
                gene-expression arm (801 vs 384,480) and 4,000× more on the ECG arm
                (12,722 vs 50,888,000). It is the standard trap in quantum kernel work.
              </p>
            </Card>

            <Card
              title="Kernel matrix"
              subtitle="A 60×60 thumbnail of the training gram. Structure means the kernel separates patients; a uniform block means it has collapsed."
            >
              {q.kernel_preview ? (
                <>
                  <KernelHeatmap matrix={q.kernel_preview} />
                  {q.fold_stats && (
                    <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
                      <Stat
                        label="Off-diagonal mean"
                        value={Number(q.fold_stats.kernel_offdiag_mean).toFixed(3)}
                        hint="similarity between different patients"
                      />
                      <Stat
                        label="Off-diagonal SD"
                        value={Number(q.fold_stats.kernel_offdiag_sd).toFixed(3)}
                        hint="spread — near zero would mean concentration"
                      />
                      <Stat
                        label="Wall clock"
                        value={`${Number(q.fold_stats.seconds).toFixed(2)}s`}
                        hint="whole fold"
                      />
                    </div>
                  )}
                </>
              ) : (
                <p className="text-sm text-slate-500">
                  No cached gram for this fold.
                </p>
              )}
            </Card>
          </>
        )}
      </Resolve>

      <Card
        title="Bandwidth sweep"
        subtitle="How the encoding scale was chosen, and whether it mattered."
      >
        <Resolve call={bandwidth}>
          {(b) => (
            <>
              <div className="space-y-2">
                {b.candidates.map((c) => {
                  // Keys arrive as JSON floats ("1.0"), which String(1.0)
                  // renders as "1" -- so match numerically, not textually.
                  const auroc = lookup(b.mean_auroc_by_c, c) ?? 0;
                  const votes = lookup(b.per_fold_votes, c) ?? 0;
                  return (
                    <div key={c} className="flex items-center gap-3">
                      <span className="w-12 shrink-0 text-xs tabular-nums text-slate-500">
                        {c}
                      </span>
                      <div className="h-2 w-full rounded-full bg-slate-100">
                        <div
                          className={`h-2 rounded-full ${
                            c === b.currently_used_c ? "bg-slate-900" : "bg-slate-300"
                          }`}
                          style={{ width: `${auroc * 100}%` }}
                        />
                      </div>
                      <span className="w-16 shrink-0 text-right text-xs tabular-nums text-slate-600">
                        {auroc.toFixed(4)}
                      </span>
                      <span className="w-16 shrink-0 text-right text-[11px] text-slate-400">
                        {votes > 0 ? `${votes} votes` : ""}
                      </span>
                    </div>
                  );
                })}
              </div>
              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
                <Stat label="CV pick" value={b.selected_c} hint={b.selection} />
                <Stat label="In use" value={b.currently_used_c} hint="what produced the results" />
                <Stat
                  label="Curve"
                  value={b.curve_is_flat ? "Flat" : "Peaked"}
                  hint={b.curve_is_flat ? "choice barely matters" : "choice matters"}
                />
              </div>
              {!b.matches_current && (
                <p className="mt-4 rounded-md bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
                  The sweep prefers c = {b.selected_c}, but the reported results use
                  c = {b.currently_used_c}. This was not silently corrected: changing c
                  invalidates every cached kernel, score and interval. Because the curve
                  is flat the difference is immaterial, and showing the disagreement is
                  more useful than hiding it.
                </p>
              )}
            </>
          )}
        </Resolve>
      </Card>

      <Card
        title="Cost as the circuit widens"
        subtitle="The near-term-hardware argument, measured rather than asserted."
      >
        <Resolve call={scaling}>
          {(s) => (
            <>
              <table className="w-full text-sm">
                <thead className="border-b text-left text-xs uppercase text-slate-500">
                  <tr>
                    <th className="py-2">Qubits</th>
                    <th>Seconds</th>
                    <th>ms / patient</th>
                    <th>Active dims</th>
                  </tr>
                </thead>
                <tbody>
                  {s.result.measurements.map((m) => (
                    <tr key={m.n_qubits} className="border-b last:border-0">
                      <td className="py-2 tabular-nums">{m.n_qubits}</td>
                      <td className="tabular-nums">{m.seconds.toFixed(3)}</td>
                      <td className="tabular-nums">{m.ms_per_patient.toFixed(2)}</td>
                      <td className="tabular-nums text-slate-500">{m.active_projection_dims}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mt-3 text-xs leading-relaxed text-slate-500">{s.settings.cost_note}</p>
            </>
          )}
        </Resolve>
      </Card>
    </>
  );
}

function lookup(table: Record<string, number>, key: number): number | undefined {
  const hit = Object.entries(table).find(([k]) => Number(k) === key);
  return hit?.[1];
}

function Row({ term, value }: { term: string; value: string }) {
  return (
    <div className="flex gap-3">
      <dt className="w-24 shrink-0 text-slate-400">{term}</dt>
      <dd className="text-slate-600">{value}</dd>
    </div>
  );
}

/** Similarity as lightness: dark means two patients look alike to the kernel. */
function KernelHeatmap({ matrix }: { matrix: number[][] }) {
  const flat = matrix.flat();
  const lo = Math.min(...flat);
  const hi = Math.max(...flat);
  const span = hi - lo || 1;

  return (
    <div className="overflow-x-auto">
      <div
        className="grid gap-0"
        style={{
          gridTemplateColumns: `repeat(${matrix[0].length}, 1fr)`,
          width: "min(100%, 420px)",
        }}
      >
        {matrix.map((row, i) =>
          row.map((v, j) => {
            const t = (v - lo) / span;
            return (
              <div
                key={`${i}-${j}`}
                title={v.toFixed(4)}
                style={{
                  aspectRatio: "1",
                  backgroundColor: `rgb(${Math.round(255 - t * 235)}, ${Math.round(
                    255 - t * 215
                  )}, ${Math.round(255 - t * 150)})`,
                }}
              />
            );
          })
        )}
      </div>
      <div className="mt-2 flex items-center gap-2 text-[11px] text-slate-400">
        <span>{lo.toFixed(3)}</span>
        <div
          className="h-2 w-24 rounded"
          style={{ background: "linear-gradient(to right, rgb(255,255,255), rgb(20,40,105))" }}
        />
        <span>{hi.toFixed(3)}</span>
        <span className="ml-2">similarity</span>
      </div>
    </div>
  );
}
