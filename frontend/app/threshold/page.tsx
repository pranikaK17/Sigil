"use client";
import { useMemo, useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead, Select } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";
import type { Metrics, Predictions } from "@/lib/types";

export default function ThresholdPage() {
  const { arm } = useArm();
  const [model, setModel] = useState("rbf_svm");
  const [threshold, setThreshold] = useState(0.5);

  const metrics = useApi<Metrics>("/results", { arm });
  const preds = useApi<Predictions>("/predictions", { arm, model });

  const modelOptions =
    metrics.state === "ready"
      ? metrics.data.models.map((m) => ({ value: m.name, label: m.name }))
      : [{ value: model, label: model }];

  return (
    <>
      <PageHead
        title="Threshold"
        subtitle="Move the cut-off and watch the trade-off. Computed live from held-out predictions."
      >
        <Select label="Model" value={model} onChange={setModel} options={modelOptions} />
      </PageHead>
      <LinkBadge n={4} />

      <Resolve call={preds}>
        {(p) => <ThresholdTool preds={p} threshold={threshold} setThreshold={setThreshold} />}
      </Resolve>
    </>
  );
}

function ThresholdTool({
  preds,
  threshold,
  setThreshold,
}: {
  preds: Predictions;
  threshold: number;
  setThreshold: (t: number) => void;
}) {
  const stats = useMemo(() => {
    let tp = 0, fp = 0, tn = 0, fn = 0;
    for (let i = 0; i < preds.n; i++) {
      const predicted = preds.p[i] >= threshold;
      if (preds.y[i] === 1) predicted ? tp++ : fn++;
      else predicted ? fp++ : tn++;
    }
    const sensitivity = tp + fn > 0 ? tp / (tp + fn) : 0;
    const specificity = tn + fp > 0 ? tn / (tn + fp) : 0;
    const precision = tp + fp > 0 ? tp / (tp + fp) : 0;
    const f1 = precision + sensitivity > 0
      ? (2 * precision * sensitivity) / (precision + sensitivity)
      : 0;
    return { tp, fp, tn, fn, sensitivity, specificity, precision, f1 };
  }, [preds, threshold]);

  return (
    <>
      <Card title="Operating point">
        <input
          type="range"
          min={0}
          max={1}
          step={0.001}
          value={threshold}
          onChange={(e) => setThreshold(Number(e.target.value))}
          className="w-full accent-slate-900"
        />
        <div className="mb-4 flex justify-between text-xs text-slate-400">
          <span>0.000 — flag everyone</span>
          <span className="font-mono text-sm text-slate-900">{threshold.toFixed(3)}</span>
          <span>1.000 — flag no one</span>
        </div>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat
            label="Sensitivity"
            value={`${(stats.sensitivity * 100).toFixed(1)}%`}
            hint="cases caught"
          />
          <Stat
            label="Specificity"
            value={`${(stats.specificity * 100).toFixed(1)}%`}
            hint="healthy correctly cleared"
          />
          <Stat
            label="Precision"
            value={`${(stats.precision * 100).toFixed(1)}%`}
            hint="of those flagged"
          />
          <Stat label="F1" value={stats.f1.toFixed(3)} hint="balance of the two" />
        </div>
      </Card>

      <Card
        title="Confusion matrix"
        subtitle={`All ${preds.n.toLocaleString()} held-out patients at this cut-off.`}
      >
        <div className="grid max-w-md grid-cols-2 gap-2">
          <Cell label="True positive" value={stats.tp} tone="bg-emerald-50 text-emerald-900" hint="correctly flagged" />
          <Cell label="False negative" value={stats.fn} tone="bg-red-50 text-red-900" hint="missed — the costly error" />
          <Cell label="False positive" value={stats.fp} tone="bg-amber-50 text-amber-900" hint="needless follow-up" />
          <Cell label="True negative" value={stats.tn} tone="bg-slate-50 text-slate-700" hint="correctly cleared" />
        </div>
        <p className="mt-4 text-xs leading-relaxed text-slate-500">
          For a screening test the two errors are not equal. A false negative sends someone
          home who has the disease; a false positive costs a follow-up test. Screening
          programmes therefore sit far to the left of the 0.5 default, accepting more false
          positives to miss fewer cases.
        </p>
      </Card>

      <Card title="Sensitivity and specificity across every cut-off">
        <TradeoffCurve preds={preds} threshold={threshold} />
      </Card>
    </>
  );
}

function Cell({
  label,
  value,
  tone,
  hint,
}: {
  label: string;
  value: number;
  tone: string;
  hint: string;
}) {
  return (
    <div className={`rounded-md p-4 ${tone}`}>
      <div className="text-xs uppercase tracking-wide opacity-70">{label}</div>
      <div className="mt-1 text-2xl font-semibold tabular-nums">{value.toLocaleString()}</div>
      <div className="mt-0.5 text-[11px] opacity-70">{hint}</div>
    </div>
  );
}

/** Both curves against threshold, so the crossing point is visible. */
function TradeoffCurve({ preds, threshold }: { preds: Predictions; threshold: number }) {
  const points = useMemo(() => {
    const steps = 100;
    return Array.from({ length: steps + 1 }, (_, s) => {
      const t = s / steps;
      let tp = 0, fp = 0, tn = 0, fn = 0;
      for (let i = 0; i < preds.n; i++) {
        const predicted = preds.p[i] >= t;
        if (preds.y[i] === 1) predicted ? tp++ : fn++;
        else predicted ? fp++ : tn++;
      }
      return {
        t,
        sens: tp + fn > 0 ? tp / (tp + fn) : 0,
        spec: tn + fp > 0 ? tn / (tn + fp) : 0,
      };
    });
  }, [preds]);

  const W = 560, H = 200, PAD = 28;
  const x = (t: number) => PAD + t * (W - PAD * 2);
  const y = (v: number) => H - PAD - v * (H - PAD * 2);
  const path = (key: "sens" | "spec") =>
    points.map((p, i) => `${i === 0 ? "M" : "L"} ${x(p.t)} ${y(p[key])}`).join(" ");

  return (
    <div className="overflow-x-auto">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full min-w-[420px]">
        {[0, 0.5, 1].map((g) => (
          <g key={g}>
            <line x1={PAD} x2={W - PAD} y1={y(g)} y2={y(g)} stroke="#e2e8f0" strokeWidth={1} />
            <text x={4} y={y(g) + 4} fontSize={10} fill="#94a3b8">
              {g.toFixed(1)}
            </text>
          </g>
        ))}
        <path d={path("sens")} fill="none" stroke="#0f172a" strokeWidth={2} />
        <path d={path("spec")} fill="none" stroke="#94a3b8" strokeWidth={2} strokeDasharray="4 3" />
        <line
          x1={x(threshold)}
          x2={x(threshold)}
          y1={PAD}
          y2={H - PAD}
          stroke="#ef4444"
          strokeWidth={1.5}
        />
        <text x={PAD} y={H - 8} fontSize={10} fill="#94a3b8">0.0</text>
        <text x={W - PAD - 14} y={H - 8} fontSize={10} fill="#94a3b8">1.0</text>
      </svg>
      <div className="mt-2 flex gap-4 text-xs text-slate-500">
        <span className="flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-slate-900" /> Sensitivity
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-slate-400" /> Specificity
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-red-500" /> Your cut-off
        </span>
      </div>
    </div>
  );
}
