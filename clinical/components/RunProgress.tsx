"use client";

/**
 * The pipeline running, stage by stage.
 *
 * HONESTY NOTE THAT THIS COMPONENT MUST NOT BREAK. The recording is scored in
 * one call inside another process; the backend then replays the stages it
 * actually ran, each carrying a millisecond count MEASURED by a stopwatch in
 * that process (backend/app/clinical.py). This component reveals those stages
 * one at a time for legibility, but every number it shows is real and every
 * stage it shows actually happened. It never renders a percentage or an
 * ETA it does not have, and each row says the timing was measured after the
 * step finished.
 *
 * The "choosing markers / QUBO" step a viewer expects to see is not a
 * per-recording step: the 12 markers were chosen once, before any recording
 * was seen, and sealed. That is stated in the first stage's detail and in the
 * pipeline card, rather than mimed here as if it happened just now.
 */

import { useEffect, useState } from "react";
import { Check, Loader2 } from "lucide-react";
import type { StageEvent } from "@/lib/types";

type Stage = Extract<StageEvent, { event: "stage" }>;

export default function RunProgress({
  stages,
  running,
}: {
  stages: StageEvent[];
  running: boolean;
}) {
  const done = stages.filter((s): s is Stage => s.event === "stage");
  const totals = stages.find((s) => s.event === "totals");

  // Reveal the completed stages one at a time so the run reads as a sequence
  // rather than appearing all at once. Purely presentational; the data is
  // already final when it arrives.
  const [shown, setShown] = useState(0);
  useEffect(() => {
    if (shown >= done.length) return;
    const t = setTimeout(() => setShown((n) => n + 1), 260);
    return () => clearTimeout(t);
  }, [shown, done.length]);
  useEffect(() => {
    if (done.length === 0) setShown(0);
  }, [done.length]);

  const totalMs = done.reduce((a, s) => a + s.ms, 0);

  return (
    <div className="rounded-lg border border-rule bg-white p-4">
      <div className="flex items-baseline justify-between">
        <span className="text-[13px] font-medium text-ink">
          Running the pipeline
        </span>
        {running ? (
          <span className="flex items-center gap-1.5 text-[12px] text-muted">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-teal" />
            scoring
          </span>
        ) : totals ? (
          <span className="num text-[12px] text-muted">
            {totalMs.toFixed(0)} ms measured
            {(totals as Extract<StageEvent, { event: "totals" }>).path === "warm"
              ? " · warm"
              : " · cold"}
          </span>
        ) : null}
      </div>

      <ol className="mt-3 space-y-1.5">
        {done.slice(0, shown).map((s, i) => {
          const q = s.kind === "quantum";
          return (
            <li
              key={s.stage}
              className={`flex items-start gap-2.5 rounded border p-2.5 ${
                q ? "border-teal/40 bg-teal-soft/30" : "border-rule bg-page"
              }`}
              style={{ animation: "none" }}
            >
              <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal" />
              <div className="flex-1">
                <div className="flex items-baseline gap-2">
                  <span className="flex-1 text-[12px] font-medium text-ink">
                    {i + 1}. {s.title}
                  </span>
                  {s.kind ? (
                    <span
                      className={`shrink-0 rounded px-1 py-0.5 text-[9px] font-medium uppercase ${
                        q ? "bg-teal text-white" : "bg-rule/70 text-muted"
                      }`}
                    >
                      {q ? "quantum" : "ordinary ML"}
                    </span>
                  ) : null}
                  <span className="num shrink-0 text-[11px] text-muted">
                    {s.ms.toFixed(1)} ms
                  </span>
                </div>
                <p className="mt-0.5 text-[11px] leading-relaxed text-muted">
                  {s.detail}
                </p>
              </div>
            </li>
          );
        })}

        {shown < done.length || running ? (
          <li className="flex items-center gap-2.5 p-2.5 text-[12px] text-muted">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-teal" />
            {shown < done.length
              ? done[shown]?.title ?? "…"
              : "finishing"}
          </li>
        ) : null}
      </ol>

      {shown >= done.length && totals && !running ? (
        <p className="mt-2 text-[11px] text-faint">
          Every millisecond was measured inside the scoring process after each
          step finished — nothing above is an animated estimate.
        </p>
      ) : null}
    </div>
  );
}
