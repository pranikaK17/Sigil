
"use client";
import { useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";

export default function ThresholdPage() {
  const [t, setT] = useState(0.5);

  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold">Threshold Tuning</h1>
      <p className="mb-6 text-sm text-slate-600">
        A screening test and a confirmatory test need different settings. Move the cut-off and watch the trade-off.
      </p>

      <Card title="Decision threshold">
        <div className="flex gap-3">
          <button onClick={() => setT(0.25)}
            className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
            Screening mode
          </button>
          <button onClick={() => setT(0.75)}
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm text-white">
            Confirmatory mode
          </button>
        </div>

        <input type="range" min={0} max={1} step={0.01} value={t}
          onChange={(e) => setT(parseFloat(e.target.value))}
          className="mt-5 w-full" />
        <div className="mt-1 text-sm tabular-nums">Threshold: {t.toFixed(2)}</div>

        <div className="mt-5 grid grid-cols-4 gap-3">
          <Stat label="Sensitivity" value="—" hint="of sick, caught" />
          <Stat label="Specificity" value="—" hint="of healthy, cleared" />
          <Stat label="PPV" value="—" hint="of positives, truly sick" />
          <Stat label="NPV" value="—" hint="of negatives, truly well" />
        </div>
        <p className="mt-3 text-xs text-slate-400">Real numbers appear once predictions are connected.</p>
      </Card>
    </>
  );
}