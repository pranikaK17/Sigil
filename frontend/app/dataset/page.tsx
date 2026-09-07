"use client";
import { useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";
import { postFile, type Loaded } from "@/lib/api";
import type { Dataset, IngestProfile } from "@/lib/types";

export default function DatasetPage() {
  const { arm } = useArm();
  const dataset = useApi<Dataset>("/dataset", { arm });

  return (
    <>
      <PageHead
        title="Data"
        subtitle="What the pipeline is running on, and how it was split."
      />
      <LinkBadge n={1} />

      <Card title="Cohort">
        <Resolve call={dataset}>
          {(d) => (
            <>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <Stat label="Samples" value={d.n_samples.toLocaleString()} />
                <Stat label="Features" value={d.n_features.toLocaleString()} />
                <Stat label="Positive class" value={d.positive_class} hint={d.task} />
                <Stat
                  label="Subjects"
                  value={d.n_groups ? d.n_groups.toLocaleString() : d.n_samples.toLocaleString()}
                  hint={d.grouped ? `grouped by ${d.group_key}` : "one row per subject"}
                />
              </div>
              <p className="mt-4 text-xs text-slate-500">
                Dataset <span className="font-mono">{d.dataset_id}</span>
                {d.split_source ? ` · splits from ${d.split_source}` : ` · seed ${d.seed}`}
              </p>
            </>
          )}
        </Resolve>
      </Card>

      <Card
        title="Fold manifest"
        subtitle="The single source of every split. Nothing downstream may re-split."
      >
        <Resolve call={dataset}>
          {(d) => (
            <table className="w-full text-sm">
              <thead className="border-b text-left text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2">Fold</th>
                  <th>Train</th>
                  <th>Calibration</th>
                  <th>Test</th>
                </tr>
              </thead>
              <tbody>
                {d.folds.map((f) => (
                  <tr key={f.k} className="border-b last:border-0">
                    <td className="py-2 tabular-nums">{f.k}</td>
                    <td className="tabular-nums">{f.n_train.toLocaleString()}</td>
                    <td className="tabular-nums">{f.n_calib.toLocaleString()}</td>
                    <td className="tabular-nums">{f.n_test.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Resolve>
      </Card>

      <Ingest />
    </>
  );
}

/** Deliverable 1/5: bring your own CSV and see what the pipeline would make of it. */
function Ingest() {
  const [result, setResult] = useState<Loaded<IngestProfile> | null>(null);
  const [name, setName] = useState<string>("");

  async function onPick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setName(file.name);
    setResult({ state: "loading" });
    setResult(await postFile<IngestProfile>("/ingest/profile", file));
  }

  return (
    <Card
      title="Bring your own dataset"
      subtitle="Upload a CSV to profile it. Nothing is trained here and no artifact is touched."
    >
      <label className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-slate-300 bg-white px-3 py-2 text-sm transition hover:bg-slate-50">
        <input type="file" accept=".csv" onChange={onPick} className="hidden" />
        Choose a CSV
      </label>
      {name && <span className="ml-3 font-mono text-xs text-slate-500">{name}</span>}

      {result?.state === "loading" && (
        <p className="mt-4 text-sm text-slate-400">Profiling…</p>
      )}
      {result?.state === "error" && (
        <div className="mt-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-900">
          {result.message}
        </div>
      )}

      {result?.state === "ready" && (
        <div className="mt-4">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Stat label="Rows" value={result.data.n_rows.toLocaleString()} />
            <Stat label="Columns" value={result.data.n_columns} hint={`${result.data.n_numeric_columns} numeric`} />
            <Stat
              label="Missing"
              value={`${(result.data.missing_fraction * 100).toFixed(2)}%`}
              hint={`${result.data.missing_cells.toLocaleString()} cells`}
            />
            <Stat
              label="Pipeline ready"
              value={result.data.usable ? "Yes" : "No"}
              hint={result.data.usable ? "meets the minimum" : "needs 12+ numeric columns"}
            />
          </div>

          {result.data.label_candidates.length > 0 ? (
            <div className="mt-4">
              <div className="mb-2 text-xs uppercase tracking-wide text-slate-500">
                Candidate label columns
              </div>
              <div className="space-y-1">
                {result.data.label_candidates.map((c) => (
                  <div
                    key={c.column}
                    className="flex items-center justify-between rounded-md border border-slate-200 px-3 py-2 text-sm"
                  >
                    <span className="font-mono text-xs">{c.column}</span>
                    <span className="text-xs text-slate-500">
                      {c.values.join(" / ")} · minority{" "}
                      <span className="tabular-nums">
                        {(c.minority_fraction * 100).toFixed(1)}%
                      </span>
                    </span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <p className="mt-4 rounded-md bg-amber-50 p-3 text-xs text-amber-900">
              No binary column found. The pipeline needs one column with exactly two
              values to use as the label.
            </p>
          )}

          <p className="mt-4 text-xs text-slate-500">
            Stored at <span className="font-mono">{result.data.stored_at}</span>. To take
            it further:
          </p>
          <code className="mt-2 block rounded bg-slate-900 px-3 py-2 font-mono text-[11px] text-slate-100">
            {result.data.next_command}
          </code>
        </div>
      )}
    </Card>
  );
}
