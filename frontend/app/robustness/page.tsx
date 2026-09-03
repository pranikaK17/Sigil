
import Card from "@/components/Card";
import { mockRobustness } from "@/lib/mock";

export default function RobustnessPage() {
  const r = mockRobustness;

  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold">Robustness</h1>
      <p className="mb-6 text-sm text-slate-600">
        How the result holds up under noise, rare disease prevalence, and missing markers.
      </p>

      <Card title="Noise stress test">
        <table className="w-full text-sm">
          <thead className="border-b text-left text-xs uppercase text-slate-500">
            <tr><th className="py-2">Damage</th><th>Classical</th><th>Quantum</th></tr>
          </thead>
          <tbody>
            {r.noise.map((row) => (
              <tr key={row.damage} className="border-b last:border-0">
                <td className="py-2 tabular-nums">{(row.damage * 100).toFixed(0)}%</td>
                <td className="tabular-nums">{row.classical}</td>
                <td className="tabular-nums">{row.quantum}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card title="Prevalence sweep" subtitle="Why we give risk tiers instead of a yes/no answer.">
        <table className="w-full text-sm">
          <thead className="border-b text-left text-xs uppercase text-slate-500">
            <tr><th className="py-2">Prevalence</th><th>PPV</th></tr>
          </thead>
          <tbody>
            {r.prevalence.map((row) => (
              <tr key={row.prevalence} className="border-b last:border-0">
                <td className="py-2 tabular-nums">{(row.prevalence * 100).toFixed(1)}%</td>
                <td className="tabular-nums">{(row.ppv * 100).toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card title="Marker dropout">
        <table className="w-full text-sm">
          <thead className="border-b text-left text-xs uppercase text-slate-500">
            <tr><th className="py-2">Marker removed</th><th>AUROC without</th><th>Drop</th></tr>
          </thead>
          <tbody>
            {r.dropout.map((row) => (
              <tr key={row.marker} className="border-b last:border-0">
                <td className="py-2 font-mono text-xs">{row.marker}</td>
                <td className="tabular-nums">{row.auroc_without}</td>
                <td className="tabular-nums">{row.drop}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card title="Limitations">
        <ul className="list-disc space-y-1 pl-5 text-sm text-slate-600">
          <li>Research prototype, not a diagnostic device. No clinical validation.</li>
          <li>Gene identifiers are anonymised, so no biological interpretation is possible.</li>
          <li>Selected markers are model-influential, not established causes of disease.</li>
        </ul>
      </Card>
    </>
  );
}