"use client";

/**
 * The same recording, scored by the quantum model and by the ordinary ones.
 *
 * WHY THIS IS PROMINENT AND NOT A FOOTNOTE. "Did the quantum part actually
 * help?" is the question a technical judge asks first, and the honest answer
 * is no -- an ordinary model (PCA + RBF SVM) scores higher across the test
 * set. PITCH.md says we volunteer that before we are asked. So the comparison
 * sits in the findings, not buried at the bottom.
 *
 * Two numbers per row. The left is what that model said about THIS recording
 * (its calibrated P(abnormal), from the live payload). The right is the pooled
 * AUROC for that model from the sealed scoring pass -- how well it separates
 * normal from abnormal in general. The row with the highest AUROC is marked,
 * and it is not the quantum one.
 */

import type { ExplainEntry, Workup } from "@/lib/types";
import Explain from "@/components/Explain";
import { pct, num } from "@/components/Ui";

export default function ModelCompare({
  data,
  explain,
}: {
  data: NonNullable<Workup["model_comparison"]>;
  explain?: ExplainEntry;
}) {
  const rows = [...data.rows].sort((a, b) => (b.auroc ?? 0) - (a.auroc ?? 0));

  return (
    <div className="mt-5 rounded-lg border border-rule bg-white p-4">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-[13px] font-medium text-ink">
          Quantum model vs ordinary machine learning
          <Explain entry={explain} label="model comparison" />
        </span>
      </div>

      <div className="mt-1 grid grid-cols-[1fr_auto_auto] gap-x-4 gap-y-1.5 text-[12px]">
        <span className="text-faint">model</span>
        <span className="text-right text-faint">this recording</span>
        <span className="text-right text-faint">AUROC (test set)</span>

        {rows.map((r) => {
          const best = r.name === data.best_auroc_model;
          return (
            <div key={r.name} className="contents">
              <span className="flex items-center gap-1.5">
                <span
                  className={`rounded px-1 py-0.5 text-[9px] font-medium uppercase ${
                    r.family === "quantum"
                      ? "bg-teal text-white"
                      : "bg-rule/70 text-muted"
                  }`}
                >
                  {r.family === "quantum" ? "QML" : "ML"}
                </span>
                <span
                  className={`num ${r.is_this_model ? "font-semibold text-ink" : "text-muted"}`}
                >
                  {r.name}
                </span>
                {r.is_this_model ? (
                  <span className="text-[10px] text-teal">this run</span>
                ) : null}
              </span>
              <span className="num text-right text-ink">
                {pct(r.p_abnormal)}
              </span>
              <span
                className={`num text-right ${best ? "font-semibold text-ink" : "text-muted"}`}
              >
                {num(r.auroc)}
                {best ? " ◆" : ""}
              </span>
            </div>
          );
        })}
      </div>

      <p className="mt-3 border-t border-rule pt-2 text-[12px] leading-relaxed text-muted">
        {data.note}
      </p>
    </div>
  );
}
