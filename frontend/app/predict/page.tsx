"use client";
import { useMemo, useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead, Select } from "@/components/Controls";
import { Resolve, Loading } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";
import type { Metrics, Orientation, Predictions, ShapPayload } from "@/lib/types";
import {
  clinicalTier,
  probabilityOfDisease,
  sealedTier,
  tierClasses,
  type Tiers,
} from "@/lib/orientation";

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
      <LinkBadge n={4} />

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
          const orientation = p.orientation ?? null;
          const healthyPositive = orientation?.positive_class_is_healthy ?? null;
          const sealed = sealedTier(probability, tiers);
          const clinical = clinicalTier(probability, tiers, orientation);
          const pDisease = probabilityOfDisease(probability, orientation);

          return (
            <>
              <Card title={`Patient ${index}`} subtitle={`Fold ${p.fold[index]} · model ${p.model}`}>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <Stat
                    label="P(disease)"
                    value={pDisease === null ? "—" : `${(pDisease * 100).toFixed(1)}%`}
                    hint={
                      healthyPositive === null
                        ? "orientation undeclared"
                        : healthyPositive
                          ? `1 − p, since positive is ${orientation?.positive_class}`
                          : `= p, since positive is ${orientation?.positive_class}`
                    }
                  />
                  <Stat
                    label="Clinical tier"
                    value={clinical ?? "Unknown"}
                    hint={
                      clinical === null
                        ? "arm has no declared orientation"
                        : `sealed tier "${sealed}" on P(${orientation?.positive_class})`
                    }
                  />
                  <Stat
                    label="Actual label"
                    value={
                      truth === 1
                        ? `${orientation?.positive_class ?? "Positive"}`
                        : "Not " + (orientation?.positive_class ?? "positive")
                    }
                    hint="ground truth"
                  />
                  <Stat
                    label="Correct"
                    value={(probability >= 0.5 ? 1 : 0) === truth ? "Yes" : "No"}
                    hint="at the 0.5 cut"
                  />
                </div>

                <div className="mt-4">
                  <TierBar
                    probability={probability}
                    tiers={tiers}
                    orientation={orientation}
                  />
                </div>

                <p className="mt-3 text-xs text-slate-500">
                  Raw model output is {probability.toFixed(4)} = P(
                  {orientation?.positive_class ?? "positive"}), the scale the sealed tiers
                  are defined on.{" "}
                  {healthyPositive
                    ? `On this arm the positive class is the healthy one, so a high model
                       output is reassuring and the clinical reading is inverted.`
                    : null}
                  {calib.state === "ready"
                    ? ` Tier boundaries come from ${calib.data.tiers_source}.`
                    : null}
                </p>
              </Card>

              <Card
                title="Choose a patient"
                subtitle={`${p.n.toLocaleString()} held-out cases. Most concerning first.`}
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
  orientation,
}: {
  probability: number;
  tiers: Tiers;
  orientation: Orientation | null;
}) {
  const healthy = orientation?.positive_class_is_healthy ?? null;
  // The bar is drawn on the P(positive) axis, so the CONCERN colours have to
  // follow the arm. When positive is the healthy class, the reassuring end is
  // the right-hand end and the ramp runs red -> amber -> green.
  const lowEnd = healthy === true ? "bg-red-200" : "bg-emerald-200";
  const highEnd = healthy === true ? "bg-emerald-200" : "bg-red-200";
  const neutral = healthy === null ? "bg-slate-200" : null;

  return (
    <div>
      <div className="relative h-3 w-full overflow-hidden rounded-full">
        <div className="absolute inset-0 flex">
          <div
            className={neutral ?? lowEnd}
            style={{ width: `${tiers.low * 100}%` }}
          />
          <div
            className={neutral ?? "bg-amber-200"}
            style={{ width: `${(tiers.high - tiers.low) * 100}%` }}
          />
          <div
            className={neutral ?? highEnd}
            style={{ width: `${(1 - tiers.high) * 100}%` }}
          />
        </div>
        <div
          className="absolute top-0 h-3 w-0.5 bg-slate-900"
          style={{ left: `${probability * 100}%` }}
        />
      </div>
      <div className="mt-1 flex justify-between text-[10px] text-slate-400">
        <span>{healthy === true ? "High concern" : "Low concern"}</span>
        <span>Indeterminate</span>
        <span>{healthy === true ? "Low concern" : "High concern"}</span>
      </div>
      <p className="mt-1 text-[10px] text-slate-400">
        Axis is P({orientation?.positive_class ?? "positive"}), 0 → 1.
      </p>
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
  tiers: Tiers;
}) {
  const orientation = preds.orientation ?? null;
  const [filter, setFilter] = useState<"all" | "positive" | "negative" | "wrong">("all");

  const rows = useMemo(() => {
    const all = preds.p.map((p, i) => ({ i, p, y: preds.y[i], fold: preds.fold[i] }));
    const kept = all.filter((r) => {
      if (filter === "positive") return r.y === 1;
      if (filter === "negative") return r.y === 0;
      if (filter === "wrong") return (r.p >= 0.5 ? 1 : 0) !== r.y;
      return true;
    });
    // Sort by P(disease), not by raw p. On arm C the positive class is NORM,
    // so sorting by raw p descending would put the HEALTHIEST patients at the
    // top of a clinical worklist.
    const score = (p: number) => probabilityOfDisease(p, orientation) ?? p;
    return kept.sort((a, b) => score(b.p) - score(a.p)).slice(0, 200);
  }, [preds, filter, orientation]);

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
                <th>P(disease)</th>
                <th>Clinical tier</th>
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
                  <td className="tabular-nums">
                    {(() => {
                      const d = probabilityOfDisease(r.p, orientation);
                      return d === null ? "—" : d.toFixed(4);
                    })()}
                  </td>
                  <td
                    className={`text-xs ${
                      r.i === selected ? "" : tierClasses(clinicalTier(r.p, tiers, orientation))
                    }`}
                  >
                    {clinicalTier(r.p, tiers, orientation) ?? "Unknown"}
                  </td>
                  <td className="text-xs">
                    {r.y === 1
                      ? (orientation?.positive_class ?? "Positive")
                      : "Not " + (orientation?.positive_class ?? "positive")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="mt-2 text-xs text-slate-400">
        Showing the {rows.length} highest-P(disease) matches.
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
