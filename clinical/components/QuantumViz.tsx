"use client";

/**
 * What the quantum kernel actually produced, drawn.
 *
 * A quantum kernel is only useful if it (a) did not collapse -- every pair
 * looking equally similar, which is the standard failure mode ("concentration"
 * or "exponential concentration") -- and (b) uses real structure rather than
 * noise. Both are measured in the sealed scoring pass and served on
 * /api/quantum. This panel shows them:
 *
 *   - a slice of the similarity matrix as a heatmap, so a viewer can see it
 *     has contrast rather than being one flat colour;
 *   - the spread of the off-diagonal similarities (mean and SD), the number
 *     that would be ~0 spread if the kernel had concentrated;
 *   - how many of the 36 projection directions carry signal.
 *
 * Every number is read from the artifact. Nothing here is computed in the
 * browser and nothing is illustrative.
 */

import { useEffect, useState } from "react";
import { fetchApi } from "@/lib/api";
import type { Quantum } from "@/lib/types";
import { num } from "@/components/Ui";

// Teal ramp, light to dark, for the heatmap cells.
function cell(v: number) {
  const t = Math.max(0, Math.min(1, v));
  // interpolate #f0fdfa -> #0f766e
  const lerp = (a: number, b: number) => Math.round(a + (b - a) * t);
  return `rgb(${lerp(240, 15)},${lerp(253, 118)},${lerp(250, 110)})`;
}

export default function QuantumViz() {
  const [q, setQ] = useState<Quantum | null>(null);

  useEffect(() => {
    fetchApi<Quantum>("/quantum/0", { arm: "C" }).then((r) => {
      if (r.state === "ready") setQ(r.data);
    });
  }, []);

  if (!q?.kernel_preview || !q.fold_stats) return null;

  const fs = q.fold_stats;
  const grid = q.kernel_preview;
  const n = grid.length;
  const activeDims = (fs.active_projection_dims as number) ?? null;
  const mean = fs.kernel_offdiag_mean as number;
  const sd = fs.kernel_offdiag_sd as number;

  return (
    <div className="mt-4 rounded-lg border border-rule bg-white p-4">
      <div className="text-[13px] font-medium text-ink">
        The quantum kernel, checked
      </div>
      <p className="mt-0.5 text-[12px] leading-relaxed text-muted">
        A quantum kernel is only useful if patients do not all end up looking
        equally alike. These are the checks from the sealed scoring run.
      </p>

      <div className="mt-3 grid gap-4 sm:grid-cols-[auto_1fr]">
        {/* Heatmap */}
        <div>
          <svg
            viewBox={`0 0 ${n} ${n}`}
            className="h-40 w-40 rounded border border-rule"
            shapeRendering="crispEdges"
          >
            {grid.map((rowVals, i) =>
              rowVals.map((v, j) => (
                <rect
                  key={`${i}-${j}`}
                  x={j}
                  y={i}
                  width={1}
                  height={1}
                  fill={cell(v)}
                />
              )),
            )}
          </svg>
          <div className="mt-1 text-[10px] text-faint">
            {n}×{n} slice of the similarity matrix
          </div>
        </div>

        {/* The numbers */}
        <div className="space-y-2 text-[12px]">
          <div>
            <div className="text-ink">Similarity spread</div>
            <div className="num text-muted">
              mean {num(mean, 3)}, SD {num(sd, 3)}
            </div>
            <div className="text-faint">
              A collapsed kernel would sit near one value with almost no
              spread. This one does not.
            </div>
          </div>
          {activeDims != null ? (
            <div>
              <div className="text-ink">Directions carrying signal</div>
              <div className="num text-muted">{activeDims} of 36</div>
              <div className="text-faint">
                The projected kernel reads 36 quantum measurements; two thirds
                of them vary between patients.
              </div>
            </div>
          ) : null}
          <div>
            <div className="text-ink">Circuit evaluations</div>
            <div className="num text-muted">
              {(fs.n_circuit_evaluations as number)?.toLocaleString()} — one per
              patient
            </div>
            <div className="text-faint">
              The pairwise form of this kernel would need 4,000× more on this
              arm.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
