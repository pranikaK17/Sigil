"use client";
import { useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead, FoldPicker } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";

type PanelPayload = {
  fold: number;
  selected_names: string[];
  stability: Record<string, number>;
  stability_seeds: number;
  strength: Record<string, number>;
  n_input: number;
  n_screened: number;
  n_selected: number;
  mean_pairwise_overlap: number;
  naive_top12_mean_overlap: number;
  alternatives: Record<string, string[]>;
  objective: {
    alpha: number;
    beta: number;
    gamma: number;
    num_reads: number;
    solver: string;
    raw_anneal: number;
    refined: number;
    greedy_reference: number;
  };
  fitted_on: string;
  seed: number;
};

export default function MarkersPage() {
  const { arm, nFolds } = useArm();
  const [fold, setFold] = useState(0);
  const panel = useApi<PanelPayload>(`/panel/${fold}`, { arm });

  return (
    <>
      <PageHead
        title="Marker Selection"
        subtitle="Choosing twelve markers that do not all fail on the same patient."
      >
        <FoldPicker fold={fold} setFold={setFold} nFolds={nFolds} />
      </PageHead>
      <LinkBadge n={2} />

      <Card title="Why not just take the twelve strongest">
        <p className="text-sm leading-relaxed text-slate-700">
          The twelve individually strongest markers usually track the same biological
          process, so in a patient where that process behaves atypically all twelve fail
          together. The QUBO rewards individual strength but penalises pairs that make the
          same mistakes, the way a portfolio avoids correlated holdings. The number that
          matters is shared failure, below.
        </p>
      </Card>

      <Resolve call={panel}>
        {(p) => {
          const improvement =
            (1 - p.mean_pairwise_overlap / p.naive_top12_mean_overlap) * 100;
          const maxStrength = Math.max(...Object.values(p.strength));

          return (
            <>
              <Card title="Shared failure" subtitle="Lower is better. This is the whole argument.">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <Stat
                    label="QUBO panel"
                    value={p.mean_pairwise_overlap.toFixed(3)}
                    hint="mean pairwise error overlap"
                  />
                  <Stat
                    label="Naive top-12"
                    value={p.naive_top12_mean_overlap.toFixed(3)}
                    hint="strongest markers alone"
                  />
                  <Stat
                    label="Reduction"
                    value={`${improvement.toFixed(0)}%`}
                    hint="fewer shared mistakes"
                  />
                </div>
                <div className="mt-4 space-y-2">
                  <OverlapBar
                    label="QUBO panel"
                    value={p.mean_pairwise_overlap}
                    max={p.naive_top12_mean_overlap}
                    tone="bg-emerald-500"
                  />
                  <OverlapBar
                    label="Naive top-12"
                    value={p.naive_top12_mean_overlap}
                    max={p.naive_top12_mean_overlap}
                    tone="bg-slate-400"
                  />
                </div>
              </Card>

              <Card
                title={`The panel — fold ${p.fold}`}
                subtitle={`${p.n_selected} of ${p.n_screened} screened, from ${p.n_input.toLocaleString()} measured. Fitted on ${p.fitted_on}.`}
              >
                <table className="w-full text-sm">
                  <thead className="border-b text-left text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-2">Marker</th>
                      <th className="w-1/3">Strength</th>
                      <th>Stability</th>
                    </tr>
                  </thead>
                  <tbody>
                    {p.selected_names.map((m) => (
                      <tr key={m} className="border-b last:border-0">
                        <td className="py-2 font-mono text-xs">{m}</td>
                        <td>
                          <div className="flex items-center gap-2">
                            <div className="h-1.5 w-full max-w-[140px] rounded-full bg-slate-100">
                              <div
                                className="h-1.5 rounded-full bg-slate-800"
                                style={{ width: `${(p.strength[m] / maxStrength) * 100}%` }}
                              />
                            </div>
                            <span className="tabular-nums text-xs text-slate-500">
                              {p.strength[m].toFixed(3)}
                            </span>
                          </div>
                        </td>
                        <td className="tabular-nums text-xs text-slate-500">
                          {p.stability[m]} / {p.stability_seeds} seeds
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <p className="mt-3 text-xs text-slate-500">
                  Stability is how many of {p.stability_seeds} independent anneals picked
                  that marker. A low count is not a fault — it means several markers were
                  near-equivalent for that slot.
                </p>
              </Card>

              <Card
                title="Optimiser"
                subtitle="All three objective values reported, including the one that beat the anneal."
              >
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <Stat label="Raw anneal" value={p.objective.raw_anneal.toFixed(3)} hint="simulated annealing alone" />
                  <Stat label="Greedy reference" value={p.objective.greedy_reference.toFixed(3)} hint="classical baseline" />
                  <Stat label="After refinement" value={p.objective.refined.toFixed(3)} hint="best — 1-swap refined" />
                </div>
                <p className="mt-3 text-xs text-slate-500">
                  Lower is better. The raw anneal loses to greedy here; the 1-swap
                  refinement does most of the optimisation. Reporting all three is the
                  honest version of this stage — {p.objective.solver}, {p.objective.num_reads} reads,
                  seed {p.seed}.
                </p>
              </Card>

              <Card title="Alternative selectors" subtitle="Same folds, same budget of twelve.">
                <div className="space-y-3">
                  {Object.entries(p.alternatives).map(([name, markers]) => {
                    const shared = markers.filter((m) => p.selected_names.includes(m));
                    return (
                      <div key={name} className="rounded-md border border-slate-200 p-3">
                        <div className="flex items-center justify-between">
                          <span className="font-mono text-xs">{name}</span>
                          <span className="text-xs text-slate-500">
                            {shared.length} of 12 shared with the QUBO panel
                          </span>
                        </div>
                        <div className="mt-2 flex flex-wrap gap-1">
                          {markers.map((m) => (
                            <span
                              key={m}
                              className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                                p.selected_names.includes(m)
                                  ? "bg-emerald-100 text-emerald-900"
                                  : "bg-slate-100 text-slate-500"
                              }`}
                            >
                              {m}
                            </span>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </Card>
            </>
          );
        }}
      </Resolve>
    </>
  );
}

function OverlapBar({
  label,
  value,
  max,
  tone,
}: {
  label: string;
  value: number;
  max: number;
  tone: string;
}) {
  return (
    <div className="flex items-center gap-3">
      <span className="w-28 shrink-0 text-xs text-slate-500">{label}</span>
      <div className="h-2 w-full rounded-full bg-slate-100">
        <div className={`h-2 rounded-full ${tone}`} style={{ width: `${(value / max) * 100}%` }} />
      </div>
      <span className="w-12 shrink-0 text-right text-xs tabular-nums text-slate-600">
        {value.toFixed(3)}
      </span>
    </div>
  );
}
