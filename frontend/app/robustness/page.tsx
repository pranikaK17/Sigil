"use client";
import { useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead, Select } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";

type Robustness = {
  settings: { model: string; fitted_on: string };
  result: {
    model: string;
    label_permutation: {
      real_auroc: number;
      permuted_auroc: number;
      collapsed_to_chance: boolean;
      band: [number, number];
      interpretation: string;
    };
    noise_stress: {
      baseline_auroc: number;
      curve: { noise_fraction: number; auroc: number; retention: number }[];
      noise_applied_to: string;
    };
    prevalence_sweep: {
      observed_test_prevalence: number;
      operating_point: { sensitivity: number; specificity: number };
      sweep: { prevalence: number; ppv: number; npv: number; screened_per_true_case: number }[];
    };
    marker_dropout: {
      full_panel_auroc: number;
      n_markers: number;
      replacement: string;
      per_marker: { marker: string; auroc_without: number; auroc_drop: number }[];
    };
  };
};

type Abstention = {
  settings: {
    sealed_target: number;
    confidence: string;
    threshold_fitted_on: string;
    reporting_rule?: string;
  };
  result: {
    models: {
      model: string;
      family: string;
      sweep: {
        requested_coverage: number;
        achieved_coverage: number;
        threshold: number | null;
        n_answered: number;
        accuracy: number | null;
        auroc: number | null;
        abstention_rate: number;
      }[];
    }[];
  };
};

export default function RobustnessPage() {
  const { arm } = useArm();
  const robustness = useApi<Robustness>("/robustness", { arm });
  const abstention = useApi<Abstention>("/abstention", { arm });

  return (
    <>
      <PageHead
        title="Robustness"
        subtitle="The checks that try to break the result, reported whether or not they flatter it."
      />
      <LinkBadge n={5} />

      <Resolve call={robustness}>
        {(r) => {
          const lp = r.result.label_permutation;
          const ns = r.result.noise_stress;
          const md = r.result.marker_dropout;

          return (
            <>
              <Card
                title="Leakage check — shuffled labels"
                subtitle="Destroy the labels. If the score survives, the pipeline was cheating."
              >
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <Stat label="Real labels" value={lp.real_auroc.toFixed(3)} />
                  <Stat label="Shuffled labels" value={lp.permuted_auroc.toFixed(3)} hint={`chance band ${lp.band[0]}–${lp.band[1]}`} />
                  <Stat
                    label="Verdict"
                    value={lp.collapsed_to_chance ? "Clean" : "Suspect"}
                    hint={lp.collapsed_to_chance ? "collapsed to chance" : "did not collapse"}
                  />
                </div>
                <div
                  className={`mt-4 rounded-md p-3 text-sm ${
                    lp.collapsed_to_chance
                      ? "bg-emerald-50 text-emerald-900"
                      : "bg-red-50 text-red-900"
                  }`}
                >
                  {lp.interpretation}
                </div>
              </Card>

              <Card
                title="Noise stress"
                subtitle={`Corrupting ${ns.noise_applied_to}.`}
              >
                <table className="w-full max-w-md text-sm">
                  <thead className="border-b text-left text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-2">Noise</th>
                      <th>AUROC</th>
                      <th>Retention</th>
                    </tr>
                  </thead>
                  <tbody>
                    {ns.curve.map((c) => (
                      <tr key={c.noise_fraction} className="border-b last:border-0">
                        <td className="py-2 tabular-nums">
                          {(c.noise_fraction * 100).toFixed(0)}%
                        </td>
                        <td className="tabular-nums">{c.auroc.toFixed(4)}</td>
                        <td className="tabular-nums text-slate-500">
                          {(c.retention * 100).toFixed(2)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Card>

              <Card
                title="Prevalence — what the number means in a real population"
                subtitle={`Held at sensitivity ${r.result.prevalence_sweep.operating_point.sensitivity}, specificity ${r.result.prevalence_sweep.operating_point.specificity}. Test-set prevalence was ${(r.result.prevalence_sweep.observed_test_prevalence * 100).toFixed(1)}%.`}
              >
                <table className="w-full text-sm">
                  <thead className="border-b text-left text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-2">Prevalence</th>
                      <th>PPV</th>
                      <th>NPV</th>
                      <th>Screened per case found</th>
                    </tr>
                  </thead>
                  <tbody>
                    {r.result.prevalence_sweep.sweep.map((s) => (
                      <tr key={s.prevalence} className="border-b last:border-0">
                        <td className="py-2 tabular-nums">{(s.prevalence * 100).toFixed(1)}%</td>
                        <td className="tabular-nums">{(s.ppv * 100).toFixed(1)}%</td>
                        <td className="tabular-nums">{(s.npv * 100).toFixed(1)}%</td>
                        <td className="tabular-nums text-slate-500">
                          {s.screened_per_true_case.toFixed(1)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <p className="mt-3 text-xs leading-relaxed text-slate-500">
                  This is the most important table for a screening claim. At realistic
                  population prevalence, most people flagged by any test do not have the
                  disease — a high AUROC does not change that arithmetic.
                </p>
              </Card>

              <Card
                title="Marker dropout"
                subtitle={`Remove one marker at a time, replacing it with the ${md.replacement}. A panel that collapses on one marker is fragile.`}
              >
                <div className="space-y-1.5">
                  {md.per_marker.map((m) => (
                    <div key={m.marker} className="flex items-center justify-between text-sm">
                      <span className="font-mono text-xs">{m.marker}</span>
                      <span className="tabular-nums text-xs text-slate-500">
                        {m.auroc_without.toFixed(4)}{" "}
                        <span className="text-slate-400">
                          (−{m.auroc_drop.toExponential(1)})
                        </span>
                      </span>
                    </div>
                  ))}
                </div>
                <p className="mt-3 text-xs text-slate-500">
                  Full panel: {md.full_panel_auroc.toFixed(4)} across {md.n_markers} markers.
                </p>
              </Card>
            </>
          );
        }}
      </Resolve>

      <Card
        title="Abstention"
        subtitle="Letting the model decline to answer when it is unsure."
      >
        <Resolve call={abstention}>
          {(a) => <AbstentionTable payload={a} />}
        </Resolve>
      </Card>
    </>
  );
}

function AbstentionTable({ payload }: { payload: Abstention }) {
  const models = payload.result.models;
  const [model, setModel] = useState(models[0]?.model ?? "");
  const chosen = models.find((m) => m.model === model) ?? models[0];

  return (
    <>
      <div className="mb-4">
        <Select
          label="Model"
          value={chosen.model}
          onChange={setModel}
          options={models.map((m) => ({ value: m.model, label: m.model }))}
        />
      </div>

      <table className="w-full text-sm">
        <thead className="border-b text-left text-xs uppercase text-slate-500">
          <tr>
            <th className="py-2">Requested</th>
            <th>Achieved</th>
            <th>Answered</th>
            <th>Accuracy</th>
            <th>AUROC</th>
          </tr>
        </thead>
        <tbody>
          {chosen.sweep.map((s) => (
            <tr key={s.requested_coverage} className="border-b last:border-0">
              <td className="py-2 tabular-nums">
                {(s.requested_coverage * 100).toFixed(0)}%
              </td>
              <td className="tabular-nums">{(s.achieved_coverage * 100).toFixed(1)}%</td>
              <td className="tabular-nums">{s.n_answered.toLocaleString()}</td>
              <td className="tabular-nums">
                {s.accuracy === null ? "—" : s.accuracy.toFixed(4)}
              </td>
              <td className="tabular-nums text-slate-500">
                {s.auroc === null ? "—" : s.auroc.toFixed(4)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <p className="mt-3 text-xs leading-relaxed text-slate-500">
        Confidence is {payload.settings.confidence}, with the threshold fitted on the{" "}
        {payload.settings.threshold_fitted_on}. A dash means the model answered nothing at
        that coverage, so no accuracy exists to report — that is left blank rather than
        filled in.
      </p>
    </>
  );
}
