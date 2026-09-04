
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import { get } from "@/lib/api";
import { mockDataset } from "@/lib/mock";

export default async function DatasetPage() {
  const d = await get("/dataset", mockDataset);
  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold">Dataset</h1>
      <p className="mb-6 text-sm text-slate-600">
        What we loaded, and what cleaning did to it.
      </p>

      <Card title="Overview">
        <div className="grid grid-cols-4 gap-3">
          <Stat label="Patients" value={d.n_samples} />
          <Stat label="Features" value={d.n_features.toLocaleString()} />
          <Stat label="Folds" value={d.n_folds} />
          <Stat label="Seed" value={d.seed} hint="fixed for reproducibility" />
        </div>
      </Card>

      <Card title="Data quality" subtitle="All statistics learned from training folds only.">
        <div className="grid grid-cols-3 gap-3">
          <Stat label="Values imputed" value={d.quality?.imputed ?? "—"} />
          <Stat label="Values clipped" value={d.quality?.clipped ?? "—"} />
          <Stat label="Columns dropped" value={d.quality?.dropped ?? "—"} />
        </div>
      </Card>
    </>
  );
}