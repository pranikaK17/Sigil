"use client";
import { useMemo, useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import { PageHead, Select } from "@/components/Controls";
import { Resolve, Loading } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";
import type { Metrics, Predictions, ShapPayload } from "@/lib/types";

type Calibration = {
  risk_tiers: { low: number; high: number };
  tiers_source: string;
};

export default function PredictPage() {
  const { arm } = useArm();
  const [model, setModel] = useState("rbf_svm");
  const [selected, setSelected] = useState(0);

  const metrics = useApi<Metrics>("/results", { arm });
  const preds = useApi<Predictions>("/predictions", { arm, model });
  const calib = useApi<Calibration>("/calibration", { arm });

  const modelOptions =
    metrics.state === "ready"
      ? metrics.data.models.map((m) => ({ value: m.name, label: m.name }))
      : [{ value: model, label: model }];

  return (
    <>
      <PageHead
        title="Predict"
        subtitle="Every patient below is a real held-out case, scored by a real model. Pick one."
      >
        <Select label="Model" value={model} onChange={setModel} options={modelOptions} />
      </PageHead>

      <Card title="How to read this">
        <p className="text-sm leading-relaxed text-slate-700">
          These are pooled test predictions: each patient was held out of training exactly
          once, and the probability shown is what the model gave that patient when it had
          never seen them. Nothing here is a live inference on new data — scoring an
          arbitrary patient would mean fitting a model inside the API, which this platform
          deliberately does not do.
        </p>
      </Card>

      <Resolve call={preds}>
        {(p) => {
          const tiers =
            calib.state === "ready" ? calib.data.risk_tiers : { low: 0.2, high: 0.6 };
          const index = Math.min(selected, p.n - 1);
          const probability = p.p[index];
          const truth = p.y[index];
          const tier =
            probability < tiers.low ? "Low" : probability >= tiers.high ? "High" : "Intermediate";

          return (
            <>
              <Card title={`Patient ${index}`} subtitle={`Fold ${p.fold[index]} · model ${p.model}`}>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <Stat
                    label="Probability"
                    value={`${(probability * 100).toFixed(1)}%`}
                    hint="model output"
                  />
                  <Stat
                    label="Risk tier"
                    value={tier}
                    hint={`cuts at ${tiers.low} / ${tiers.high}`}
                  />
                  <Stat
                    label="Actual label"
                    value={truth === 1 ? "Positive" : "Negative"}
                    hint="ground truth"
                  />
                  <Stat
                    label="Correct"
                    value={(probability >= 0.5 ? 1 : 0) === truth ? "Yes" : "No"}
                    hint="at the 0.5 cut"
                  />
                </div>

                <div className="mt-4">
                  <TierBar probability={probability} tiers={tiers} />
                </div>

                {calib.state === "ready" && (
                  <p className="mt-3 text-xs text-slate-500">
                    Tier boundaries come from {calib.data.tiers_source}.
                  </p>
                )}
              </Card>

              <Card
                title="Choose a patient"
                subtitle={`${p.n.toLocaleString()} held-out cases. Sorted by probability.`}
              >
                <PatientPicker preds={p} selected={index} onSelect={setSelected} tiers={tiers} />
              </Card>

              <ShapCard arm={arm} fold={p.fold[index]} />
            </>
          );
        }}
      </Resolve>
    </>
  );
}

function TierBar({
  probability,
  tiers,
}: {
  probability: number;
  tiers: { low: number; high: number };
}) {
  return (
    <div>
      <div className="relative h-3 w-full overflow-hidden rounded-full">
        <div className="absolute inset-0 flex">
          <div className="bg-emerald-200" style={{ width: `${tiers.low * 100}%` }} />
          <div className="bg-amber-200" style={{ width: `${(tiers.high - tiers.low) * 100}%` }} />
          <div className="bg-red-200" style={{ width: `${(1 - tiers.high) * 100}%` }} />
        </div>
        <div
          className="absolute top-0 h-3 w-0.5 bg-slate-900"
          style={{ left: `${probability * 100}%` }}
        />
      </div>
      <div className="mt-1 flex justify-between text-[10px] text-slate-400">
        <span>Low</span>
        <span>Intermediate</span>
        <span>High</span>
      </div>
    </div>
  );
}

function PatientPicker({
  preds,
  selected,
  onSelect,
  tiers,
}: {
  preds: Predictions;
  selected: number;
  onSelect: (i: number) => void;
  tiers: { low: number; high: number };
}) {
  const [filter, setFilter] = useState<"all" | "positive" | "negative" | "wrong">("all");

  const rows = useMemo(() => {
    const all = preds.p.map((p, i) => ({ i, p, y: preds.y[i], fold: preds.fold[i] }));
    const kept = all.filter((r) => {
      if (filter === "positive") return r.y === 1;
      if (filter === "negative") return r.y === 0;
      if (filter === "wrong") return (r.p >= 0.5 ? 1 : 0) !== r.y;
      return true;
    });
    return kept.sort((a, b) => b.p - a.p).slice(0, 200);
  }, [preds, filter]);

  return (
    <>
      <div className="mb-3 flex flex-wrap gap-1">
        {(["all", "positive", "negative", "wrong"] as const).map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`rounded-md px-2.5 py-1 text-xs capitalize transition ${
              filter === f
                ? "bg-slate-900 text-white"
                : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-100"
            }`}
          >
            {f === "wrong" ? "misclassified" : f}
          </button>
        ))}
      </div>

      {rows.length === 0 ? (
        <p className="text-sm text-slate-500">
          No patients match this filter — for this model there are none.
        </p>
      ) : (
        <div className="max-h-80 overflow-y-auto rounded-md border border-slate-200">
          <table className="w-full text-sm">
            <thead className="sticky top-0 border-b bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Patient</th>
                <th>Fold</th>
                <th>Probability</th>
                <th>Tier</th>
                <th>Actual</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr
                  key={r.i}
                  onClick={() => onSelect(r.i)}
                  className={`cursor-pointer border-b last:border-0 transition ${
                    r.i === selected ? "bg-slate-900 text-white" : "hover:bg-slate-50"
                  }`}
                >
                  <td className="px-3 py-1.5 tabular-nums">{r.i}</td>
                  <td className="tabular-nums">{r.fold}</td>
                  <td className="tabular-nums">{r.p.toFixed(4)}</td>
                  <td className="text-xs">
                    {r.p < tiers.low ? "Low" : r.p >= tiers.high ? "High" : "Intermediate"}
                  </td>
                  <td className="text-xs">{r.y === 1 ? "Positive" : "Negative"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="mt-2 text-xs text-slate-400">
        Showing the {rows.length} highest-probability matches.
      </p>
    </>
  );
}

function ShapCard({ arm, fold }: { arm: string; fold: number }) {
  const shap = useApi<ShapPayload>(`/shap/${fold}`, { arm });

  return (
    <Card
      title="Explanation"
      subtitle="Which markers moved this fold's model. Influence, not biological cause."
    >
      {shap.state === "loading" ? (
        <Loading />
      ) : (
        <Resolve call={shap}>
          {(s) => {
            const max = Math.max(...s.ranking.map((r) => r.mean_abs_shap));
            return (
              <>
                <div className="space-y-2">
                  {s.ranking.map((r) => (
                    <div key={r.marker} className="flex items-center gap-3">
                      <span className="w-28 shrink-0 font-mono text-[11px] text-slate-600">
                        {r.marker}
                      </span>
                      <div className="h-2 w-full rounded-full bg-slate-100">
                        <div
                          className={`h-2 rounded-full ${
                            r.mean_signed_shap >= 0 ? "bg-slate-800" : "bg-slate-400"
                          }`}
                          style={{ width: `${(r.mean_abs_shap / max) * 100}%` }}
                        />
                      </div>
                      <span className="w-16 shrink-0 text-right text-xs tabular-nums text-slate-500">
                        {r.mean_abs_shap.toFixed(4)}
                      </span>
                    </div>
                  ))}
                </div>
                <p className="mt-3 text-xs text-slate-500">
                  {s.explainer} on {s.model}, fold {s.fold}. Background: {s.background}.
                  These are fold-level attributions, not a per-patient explanation.
                </p>
              </>
            );
          }}
        </Resolve>
      )}
    </Card>
  );
}
