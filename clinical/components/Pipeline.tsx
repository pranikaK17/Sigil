"use client";

/**
 * Which part of this is quantum, and which part is ordinary machine learning.
 *
 * This is the question the project gets asked first and the easiest one to
 * answer misleadingly. Two of the eight steps are quantum; the other six are
 * ordinary Python. Blurring that boundary reads as evasion to anyone who knows
 * the field, and reads as magic to anyone who does not. Both are worse than
 * the plain split.
 *
 * The verdict line is deliberately part of the same card rather than a
 * footnote: on this dataset the quantum steps did not produce a more accurate
 * model, and saying so beside the diagram is more convincing than being asked.
 *
 * Every word is served from /api/clinical/vocabulary.
 */

import type { Pipeline as PipelineData } from "@/lib/types";

export default function Pipeline({ data }: { data: PipelineData }) {
  const quantum = data.stages.filter((s) => s.kind === "quantum");

  return (
    <div className="rounded-lg border border-rule bg-white p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-[15px] font-semibold text-ink">
          Which part of this is quantum?
        </h3>
        <span className="text-[12px] text-muted">
          {quantum.length} of {data.stages.length} steps
        </span>
      </div>

      <p className="mt-1.5 text-[13px] leading-relaxed text-muted">
        {data.note}
      </p>

      <ol className="mt-4 space-y-1.5">
        {data.stages.map((s) => {
          const q = s.kind === "quantum";
          return (
            <li
              key={s.n}
              className={`rounded border p-3 ${
                q ? "border-teal/40 bg-teal-soft/30" : "border-rule bg-page"
              }`}
            >
              <div className="flex items-baseline gap-2">
                <span className="num w-4 shrink-0 text-[11px] text-faint">
                  {s.n}
                </span>
                <span className="flex-1 text-[13px] font-medium text-ink">
                  {s.name}
                </span>
                <span
                  className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide ${
                    q ? "bg-teal text-white" : "bg-rule/70 text-muted"
                  }`}
                >
                  {q ? "quantum" : "ordinary ML"}
                </span>
              </div>
              <p className="mt-1 pl-6 text-[12px] leading-relaxed text-muted">
                {s.what}
              </p>
              {s.why_quantum ? (
                <p className="mt-1 pl-6 text-[12px] leading-relaxed text-teal">
                  Why quantum here: {s.why_quantum}
                </p>
              ) : null}
            </li>
          );
        })}
      </ol>

      {/* Volunteered, not extracted. */}
      <div className="mt-4 rounded border border-rule bg-page p-3">
        <div className="text-[12px] font-semibold text-ink">
          Did the quantum part win?
        </div>
        <p className="mt-1 text-[12px] leading-relaxed text-muted">
          {data.verdict}
        </p>
        <p className="mt-1.5 text-[12px] leading-relaxed text-muted">
          {data.hardware}
        </p>
      </div>
    </div>
  );
}
