
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import { mockQuantum } from "@/lib/mock";

export default function QuantumPage() {
  const q = mockQuantum;
  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold">Quantum Engine</h1>
      <p className="mb-6 text-sm text-slate-600">
        Each patient is encoded into a twelve-qubit circuit. We compare patients by comparing what comes out.
      </p>

      <Card title="Configuration">
        <div className="grid grid-cols-4 gap-3">
          <Stat label="Qubits" value={q.n_qubits} />
          <Stat label="Bandwidth c" value={q.c} hint="tuned by sweep" />
          <Stat label="Build time" value={`${q.seconds.toFixed(1)}s`} hint="one circuit per patient" />
          <Stat label="Kernel variance" value={q.kernel_variance.toFixed(4)} hint="near zero means collapse" />
        </div>
      </Card>

      <Card title="Patient similarity" subtitle="Brighter means more similar.">
        <p className="text-sm text-slate-400">Heatmap not computed yet</p>
      </Card>

      <Card title="Circuit learning its own encoding" subtitle="Kernel-target alignment across training steps.">
        <p className="text-sm text-slate-600">
          Alignment rose from {q.alignment_history[0]} to {q.alignment_history[q.alignment_history.length - 1]} over {q.alignment_history.length} steps.
        </p>
      </Card>

      <Card title="Bandwidth sweep" subtitle="Skipping this is the most common reason quantum results look bad.">
        <table className="w-full text-sm">
          <thead className="border-b text-left text-xs uppercase text-slate-500">
            <tr><th className="py-2">c</th><th>AUROC</th></tr>
          </thead>
          <tbody>
            {q.bandwidth_sweep.sweep.map((row) => (
              <tr key={row.c} className="border-b last:border-0">
                <td className="py-2 tabular-nums">{row.c}</td>
                <td className="tabular-nums">{row.auroc}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </>
  );
}