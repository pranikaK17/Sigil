"use client";

/**
 * The pipeline for one replay arm — as an explanation, and as a demo.
 *
 * Two modes, same data:
 *
 *   static  — all seven stages listed at once, for reading.
 *   run     — press the button and they reveal one at a time, for showing.
 *
 * WHAT THE NUMBERS ARE. Every figure on a stage was measured during the
 * SCORING RUN, when the pipeline was run across all five folds, and each stage
 * names the artifact it came from. They are NOT timings of a request happening
 * now: these arms have no live path, and animating a fake one on the screen
 * that carries the measurements would be the exact dishonesty the ECG route's
 * progress stepper was careful to avoid. The `measured_when` line says so, and
 * it is rendered, not optional.
 *
 * Two of the seven stages are quantum and each says why. Blurring that boundary
 * reads as evasion to anyone who knows the field and as magic to anyone who
 * does not.
 */

import { useCallback, useEffect, useState } from "react";
import { Check, Loader2, Play, RotateCcw } from "lucide-react";

import type { ReplayPipeline } from "@/lib/types";

export default function ArmPipeline({
  data,
  runnable = false,
  onFinish,
}: {
  data: ReplayPipeline;
  /** Show the demo controls and reveal stages one at a time. */
  runnable?: boolean;
  onFinish?: () => void;
}) {
  // shown = how many stages are visible. Static mode shows all of them.
  const [shown, setShown] = useState(runnable ? 0 : data.stages.length);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    if (!running) return;
    if (shown >= data.stages.length) {
      setRunning(false);
      onFinish?.();
      return;
    }
    const t = setTimeout(() => setShown((n) => n + 1), 420);
    return () => clearTimeout(t);
  }, [running, shown, data.stages.length, onFinish]);

  const start = useCallback(() => {
    setShown(0);
    setRunning(true);
  }, []);

  const done = !running && shown >= data.stages.length;

  return (
    <div className="rounded-lg border border-rule bg-white p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-[15px] font-semibold text-ink">
          How a result is produced on this arm
        </h3>
        <span className="text-[12px] text-muted">
          {data.n_quantum} of {data.n_total} steps are quantum
        </span>
      </div>
      <p className="mt-1.5 text-[13px] leading-relaxed text-muted">
        {data.note}
      </p>

      {runnable ? (
        <button
          onClick={start}
          disabled={running}
          className="mt-3 inline-flex items-center gap-1.5 rounded bg-teal px-3.5 py-1.5 text-[13px] font-medium text-white disabled:opacity-50"
        >
          {running ? (
            <>
              <Loader2 className="h-3.5 w-3.5 animate-spin" /> Walking the
              pipeline…
            </>
          ) : done ? (
            <>
              <RotateCcw className="h-3.5 w-3.5" /> Run it again
            </>
          ) : (
            <>
              <Play className="h-3.5 w-3.5" /> Walk the pipeline
            </>
          )}
        </button>
      ) : null}

      <ol className="mt-4 space-y-1.5">
        {data.stages.slice(0, shown).map((s) => {
          const q = s.kind === "quantum";
          return (
            <li
              key={s.n}
              className={`rounded border p-3 ${
                q ? "border-teal/40 bg-teal-soft/30" : "border-rule bg-page"
              }`}
            >
              <div className="flex items-baseline gap-2">
                <Check className="h-3.5 w-3.5 shrink-0 translate-y-0.5 text-teal" />
                <span className="flex-1 text-[13px] font-medium text-ink">
                  {s.n}. {s.name}
                </span>
                {s.stat ? (
                  <span className="num shrink-0 text-[13px] font-semibold text-ink">
                    {s.stat}
                    <span className="ml-1 text-[11px] font-normal text-muted">
                      {s.stat_label}
                    </span>
                  </span>
                ) : null}
                <span
                  className={`shrink-0 rounded px-1.5 py-0.5 text-[9px] font-medium uppercase tracking-wide ${
                    q ? "bg-teal text-white" : "bg-rule/70 text-muted"
                  }`}
                >
                  {q ? "quantum" : "ordinary ML"}
                </span>
              </div>

              {s.what ? (
                <p className="mt-1 pl-5 text-[12px] leading-relaxed text-muted">
                  {s.what}
                </p>
              ) : null}
              {s.detail ? (
                <p className="num mt-1 pl-5 text-[12px] leading-relaxed text-muted">
                  {s.detail}
                </p>
              ) : null}
              {s.why_quantum ? (
                <p className="mt-1 pl-5 text-[12px] leading-relaxed text-teal">
                  Why quantum here: {s.why_quantum}
                </p>
              ) : null}
              <p className="num mt-1 pl-5 text-[10px] text-faint">
                measured in {s.source}
              </p>
            </li>
          );
        })}

        {running ? (
          <li className="flex items-center gap-2 p-3 text-[12px] text-muted">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-teal" />
            {data.stages[shown]?.name ?? "finishing"}
          </li>
        ) : null}
      </ol>

      {/* Rendered, never optional: these are scoring-run figures. */}
      {shown > 0 ? (
        <p className="mt-3 border-t border-rule pt-2 text-[11px] leading-relaxed text-faint">
          {data.measured_when} {data.hardware}
        </p>
      ) : null}
    </div>
  );
}
