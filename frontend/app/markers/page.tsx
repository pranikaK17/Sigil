
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import { mockPanel } from "@/lib/mock";

export default function MarkersPage() {
  const p = mockPanel;
  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold">Marker Selection</h1>
      <p className="mb-6 text-sm text-slate-600">
        Twenty thousand measurements reduced to twelve that a clinic could actually afford to run.
      </p>

      <Card title="The reduction">
        <div className="flex items-center gap-4">
          <Stat label="Measured" value={p.n_input.toLocaleString()} />
          <span className="text-2xl text-slate-300">→</span>
          <Stat label="Screened" value={p.n_screened} hint="statistical filter" />
          <span className="text-2xl text-slate-300">→</span>
          <Stat label="Selected" value={p.n_selected} hint="quantum optimiser" />
        </div>
      </Card>

      <Card title="Panel diversity" subtitle="Heatmaps will appear here once computed.">
        <p className="text-sm text-slate-400">Not computed yet</p>
      </Card>

      <Card title="Selected markers" subtitle="Chosen independently in each of the five folds.">
        <div className="flex flex-wrap gap-2">
          {p.selected_names.map((g: string) => (
            <span key={g} className="rounded-full bg-slate-900 px-3 py-1 font-mono text-xs text-white">
              {g}
            </span>
          ))}
        </div>
      </Card>
    </>
  );
}