"use client";
import { useState } from "react";
import Card from "@/components/Card";
import LinkBadge from "@/components/LinkBadge";
import { PageHead, Select } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";
import type { Metrics, ModelRow, Verdict } from "@/lib/types";

const COLUMNS: { key: keyof ModelRow; label: string; digits: number }[] = [
  { key: "auroc", label: "AUROC", digits: 3 },
  { key: "auprc", label: "AUPRC", digits: 3 },
  { key: "sensitivity", label: "Sens", digits: 3 },
  { key: "specificity", label: "Spec", digits: 3 },
  { key: "f1", label: "F1", digits: 3 },
  { key: "ece", label: "ECE", digits: 3 },
];

export default function ScoreboardPage() {
  const { arm } = useArm();
  const [sortBy, setSortBy] = useState<string>("auroc");
  const metrics = useApi<Metrics>("/results", { arm });
  const verdict = useApi<Verdict>("/verdict", { arm });

  return (
    <>
      <PageHead
        title="Scoreboard"
        subtitle="Every model on the same folds and the same twelve markers."
      >
        <Select
          label="Sort by"
          value={sortBy}
          onChange={setSortBy}
          options={COLUMNS.map((c) => ({ value: String(c.key), label: c.label }))}
        />
      </PageHead>
      <LinkBadge n={5} />

      <Card
        title="Results"
        subtitle="Pooled across folds — every patient tested exactly once. Intervals are paired bootstraps."
      >
        <Resolve call={metrics}>
          {(m) => {
            const rows = [...m.models].sort(
              (a, b) => Number(b[sortBy as keyof ModelRow]) - Number(a[sortBy as keyof ModelRow])
            );
            return (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="border-b text-left text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-2 pr-3">Model</th>
                      <th className="pr-3">Family</th>
                      {COLUMNS.map((c) => (
                        <th key={String(c.key)} className="pr-3">{c.label}</th>
                      ))}
                      <th>95% CI on AUROC</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((x) => (
                      <tr key={x.name} className="border-b last:border-0">
                        <td className="py-2 pr-3 font-mono text-xs">{x.name}</td>
                        <td className="pr-3">
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] ${
                              x.family === "classical"
                                ? "bg-slate-100 text-slate-600"
                                : "bg-indigo-100 text-indigo-800"
                            }`}
                          >
                            {x.family}
                          </span>
                        </td>
                        {COLUMNS.map((c) => (
                          <td key={String(c.key)} className="pr-3 tabular-nums">
                            {Number(x[c.key]).toFixed(c.digits)}
                          </td>
                        ))}
                        <td className="tabular-nums text-xs text-slate-500">
                          [{x.auroc_lo.toFixed(3)}, {x.auroc_hi.toFixed(3)}]
                          {x.auroc_lo === x.auroc_hi && (
                            <span className="ml-1 text-amber-600">zero-width</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          }}
        </Resolve>
      </Card>

      <Card title="Per-fold AUROC" subtitle="A single pooled number can hide a fold that failed.">
        <Resolve call={metrics}>
          {(m) => (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="border-b text-left text-xs uppercase text-slate-500">
                  <tr>
                    <th className="py-2">Model</th>
                    {Array.from({ length: m.n_folds }, (_, k) => (
                      <th key={k}>Fold {k}</th>
                    ))}
                    <th>SD</th>
                  </tr>
                </thead>
                <tbody>
                  {m.models.map((x) => (
                    <tr key={x.name} className="border-b last:border-0">
                      <td className="py-2 font-mono text-xs">{x.name}</td>
                      {x.auroc_per_fold.map((v, k) => (
                        <td key={k} className="tabular-nums">{v.toFixed(3)}</td>
                      ))}
                      <td className="tabular-nums text-slate-500">
                        {x.auroc_fold_sd.toFixed(3)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Resolve>
      </Card>

      <Card title="Cost" subtitle="Objective 6 asks for computational efficiency, not just accuracy.">
        <Resolve call={metrics}>
          {(m) => (
            <table className="w-full text-sm">
              <thead className="border-b text-left text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2">Model</th>
                  <th>Train (s)</th>
                  <th>Inference (ms)</th>
                </tr>
              </thead>
              <tbody>
                {m.models.map((x) => (
                  <tr key={x.name} className="border-b last:border-0">
                    <td className="py-2 font-mono text-xs">{x.name}</td>
                    <td className="tabular-nums">{x.train_seconds.toFixed(3)}</td>
                    <td className="tabular-nums">{x.infer_ms.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Resolve>
      </Card>

      <Card
        title={
          arm === "A"
            ? "Pre-registered primary comparison"
            : "Primary comparison, under the sealed rule"
        }
        subtitle={
          arm === "A"
            ? "Fixed in the sealed protocol before anything was scored."
            : "The rule is the one the protocol names, applied unchanged. But this arm's protocol was recorded after its results, in commitment_addendum/ — do not describe it as pre-registered."
        }
      >
        <Resolve call={verdict}>
          {(v) => {
            const c = v.primary_comparison;
            const significant =
              c.computed && c.delta_lo !== null && c.delta_hi !== null &&
              (c.delta_lo > 0 || c.delta_hi < 0);

            return (
              <>
                <p className="text-sm">
                  <span className="font-mono text-xs">{c.quantum}</span> minus{" "}
                  <span className="font-mono text-xs">{c.classical}</span>
                </p>
                <p className="mt-2 text-sm leading-relaxed text-slate-700">{c.statement}</p>
                <div
                  className={`mt-3 rounded-md p-3 text-sm ${
                    significant
                      ? "bg-emerald-50 text-emerald-900"
                      : "bg-slate-100 text-slate-700"
                  }`}
                >
                  {significant ? (
                    "The interval excludes zero. The difference is statistically significant."
                  ) : (
                    <>
                      <strong>No claim of quantum advantage.</strong> The interval includes
                      zero. This is the honest result and it matches the published
                      literature.
                    </>
                  )}
                </div>

                {v.substitute_comparison && (
                  <div className="mt-4 rounded-md bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
                    <strong>Declared protocol deviation.</strong>{" "}
                    {v.substitute_comparison.statement ??
                      `The sealed comparison named ${c.quantum}, which was not built. A substitution is reported separately rather than scored under the sealed name.`}
                  </div>
                )}

                {!c.computed && (
                  <div className="mt-4 rounded-md bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
                    <strong>The sealed test was not computable.</strong> {c.note ?? ""} It is
                    reported as not computed rather than quietly swapped for a different
                    model.
                  </div>
                )}
              </>
            );
          }}
        </Resolve>
      </Card>
    </>
  );
}
