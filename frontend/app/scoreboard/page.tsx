
import Card from "@/components/Card";
import { mockMetrics } from "@/lib/mock";

export default function ScoreboardPage() {
  const m = mockMetrics;
  const c = m.primary_comparison;
  const significant = c.delta_lo > 0 || c.delta_hi < 0;

  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold">Scoreboard</h1>
      <p className="mb-6 text-sm text-slate-600">
        Every model on the same folds and the same twelve markers.
      </p>

      <Card title="AUROC with 95% confidence intervals">
        <table className="w-full text-sm">
          <thead className="border-b text-left text-xs uppercase text-slate-500">
            <tr><th className="py-2">Model</th><th>Family</th><th>AUROC</th><th>95% CI</th></tr>
          </thead>
          <tbody>
            {m.models.map((x) => (
              <tr key={x.name} className="border-b last:border-0">
                <td className="py-2 font-mono text-xs">{x.name}</td>
                <td className="text-xs text-slate-500">{x.family}</td>
                <td className="tabular-nums">{x.auroc.toFixed(3)}</td>
                <td className="tabular-nums text-slate-500">[{x.auroc_lo.toFixed(3)}, {x.auroc_hi.toFixed(3)}]</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card title="Pre-registered primary comparison">
        <p className="text-sm">
          <span className="font-medium">{c.quantum}</span> minus{" "}
          <span className="font-medium">{c.classical}</span> ={" "}
          <span className="tabular-nums font-semibold">
            {c.delta_auroc >= 0 ? "+" : ""}{c.delta_auroc.toFixed(3)}
          </span>{" "}
          <span className="tabular-nums text-slate-500">
            [{c.delta_lo.toFixed(3)}, {c.delta_hi.toFixed(3)}]
          </span>
        </p>
        <div className={`mt-3 rounded-md p-3 text-sm ${significant ? "bg-emerald-50 text-emerald-900" : "bg-slate-100 text-slate-700"}`}>
          {significant ? (
            <>The interval excludes zero. The difference is statistically significant.</>
          ) : (
            <><strong>The interval includes zero.</strong> We make no claim of quantum advantage. This is the honest result and it matches the published literature.</>
          )}
        </div>
      </Card>
    </>
  );
}