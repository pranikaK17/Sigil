
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import { mockPredict } from "@/lib/mock";

export default function PredictPage() {
  const p = mockPredict;
  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold">Predict</h1>
      <p className="mb-6 text-sm text-slate-600">
        One patient: probability, risk tier, and an explanation.
      </p>

      <Card title="Result">
        <div className="grid grid-cols-3 gap-3">
          <Stat label="Probability" value={`${(p.probability * 100).toFixed(0)}%`} />
          <Stat label="Risk tier" value={p.tier} />
          <Stat label="Confidence" value={p.confidence} />
        </div>
        <div className="mt-4 rounded-md bg-amber-50 p-3 text-sm text-amber-900">
          Recommended action: {p.action}
        </div>
      </Card>

      <Card title="Explanation" subtitle="Model influence, not biological cause.">
        <div className="space-y-2">
          {p.shap.map((s) => (
            <div key={s.marker} className="flex items-center justify-between text-sm">
              <span className="font-mono text-xs">{s.marker}</span>
              <span className={`tabular-nums ${s.value >= 0 ? "text-emerald-700" : "text-red-700"}`}>
                {s.value >= 0 ? "+" : ""}{s.value.toFixed(2)}
              </span>
            </div>
          ))}
        </div>
      </Card>
    </>
  );
}