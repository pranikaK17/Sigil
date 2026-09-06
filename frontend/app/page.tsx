"use client";
import Link from "next/link";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import { PageHead } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";
import type { Dataset, Metrics, Seal, Verdict } from "@/lib/types";

export default function OverviewPage() {
  const { arm } = useArm();
  const dataset = useApi<Dataset>("/dataset", { arm });
  const metrics = useApi<Metrics>("/results", { arm });
  const verdict = useApi<Verdict>("/verdict", { arm });
  const seal = useApi<Seal>("/seal");

  return (
    <>
      <PageHead
        title="Overview"
        subtitle="A hybrid quantum-classical pipeline for early disease detection, measured under a sealed protocol."
      />

      <Card title="Dataset in play">
        <Resolve call={dataset}>
          {(d) => (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <Stat label="Samples" value={d.n_samples.toLocaleString()} hint={d.dataset_id} />
              <Stat label="Features" value={d.n_features.toLocaleString()} hint="before selection" />
              <Stat label="Folds" value={d.n_folds} hint={d.grouped ? `grouped by ${d.group_key}` : `seed ${d.seed}`} />
              <Stat label="Task" value={d.positive_class} hint={d.task} />
            </div>
          )}
        </Resolve>
      </Card>

      <Card
        title="Best measured model"
        subtitle="Pooled across folds, every patient tested exactly once."
      >
        <Resolve call={metrics}>
          {(m) => {
            const ranked = [...m.models].sort((a, b) => b.auroc - a.auroc);
            const best = ranked[0];
            const quantum = ranked.find((x) => x.family !== "classical");
            return (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <Stat
                  label="Top AUROC"
                  value={best.auroc.toFixed(3)}
                  hint={best.name}
                />
                <Stat
                  label="Best quantum arm"
                  value={quantum ? quantum.auroc.toFixed(3) : "—"}
                  hint={quantum ? quantum.name : "no quantum arm scored"}
                />
                <Stat label="Models compared" value={m.models.length} hint="same folds, same panel" />
                <Stat label="Panel size" value={m.panel_size} hint="markers per patient" />
              </div>
            );
          }}
        </Resolve>
      </Card>

      <Card title="Pre-registered verdict" subtitle="Decided by the sealed rule, not chosen after the fact.">
        <Resolve call={verdict}>
          {(v) => {
            const c = v.primary_comparison;
            const significant =
              c.computed && c.delta_lo !== null && c.delta_hi !== null &&
              (c.delta_lo > 0 || c.delta_hi < 0);
            return (
              <>
                <p className="text-sm text-slate-700">{c.statement}</p>
                <div
                  className={`mt-3 rounded-md p-3 text-sm ${
                    significant
                      ? "bg-emerald-50 text-emerald-900"
                      : "bg-slate-100 text-slate-700"
                  }`}
                >
                  {significant
                    ? "The interval excludes zero — the difference is statistically real."
                    : "No claim of quantum advantage. The interval includes zero, which is the expected and honest outcome."}
                </div>
                <Link href="/scoreboard" className="mt-3 inline-block text-xs text-slate-500 underline">
                  See every model and interval →
                </Link>
              </>
            );
          }}
        </Resolve>
      </Card>

      <Card title="Evaluation seal" subtitle="The protocol was fixed before any result was computed.">
        <Resolve call={seal}>
          {(s) => (
            <>
              <code className="block break-all rounded bg-slate-900 px-3 py-2 font-mono text-[11px] text-slate-100">
                {s.hash}
              </code>
              <p className="mt-2 text-xs text-slate-500">
                Sealed {s.sealed_on} · {s.algorithm}
              </p>
              {!s.published && (
                <p className="mt-2 rounded-md bg-amber-50 p-2 text-xs text-amber-900">
                  Not yet published to a public timestamp. Until it is, the seal proves
                  internal consistency but not precedence.
                </p>
              )}
            </>
          )}
        </Resolve>
      </Card>
    </>
  );
}
