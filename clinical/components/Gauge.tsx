"use client";

/**
 * One condition, one gauge.
 *
 * TWO THINGS EVERY GAUGE CARRIES, AND WHY THEY ARE ON THE GAUGE ITSELF. A
 * screenshot of a single gauge travels: into a slide, into a chat, in front of
 * someone who never saw the page around it. So the head's AUROC with its
 * confidence interval, and the non-sealed label where it applies, are drawn
 * inside the gauge rather than in a caption above the row.
 *
 * NO SIGN INVERSION HAPPENS HERE. `p_present` arrives oriented from the
 * backend. NORM is the one head where a high number is reassuring, and it says
 * so instead of being flipped.
 */

import type { ConditionRow } from "@/lib/types";
import { Chip, num, pct } from "./Ui";

function tone(row: ConditionRow) {
  // NORM is inverted in MEANING, not in arithmetic: a high P(normal) is the
  // reassuring end, a high P(condition present) is the concerning one.
  const concerning = row.higher_is_reassuring
    ? 1 - row.p_present
    : row.p_present;
  if (concerning >= 0.6) return "clay";
  if (concerning >= 0.2) return "amber";
  return "teal";
}

const BAR: Record<string, string> = {
  teal: "bg-teal",
  amber: "bg-amber",
  clay: "bg-clay",
};

export default function Gauge({ row }: { row: ConditionRow }) {
  const t = tone(row);
  return (
    <div className="rounded-lg border border-rule bg-white p-4">
      <div className="flex items-baseline justify-between gap-2">
        <div className="font-semibold text-ink">{row.condition}</div>
        <div className="num text-xl font-semibold text-ink">
          {pct(row.p_present, 1)}
        </div>
      </div>

      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-rule">
        <div
          className={`h-full ${BAR[t]}`}
          style={{ width: `${Math.round(row.p_present * 100)}%` }}
        />
      </div>

      <div className="mt-2 text-[12px] leading-snug text-muted">{row.means}</div>

      <div className="mt-3 flex flex-wrap items-center gap-1.5">
        {row.sealed ? (
          <Chip tone="teal" title="This is the task named in commitment/protocol.yaml.">
            sealed task
          </Chip>
        ) : (
          <Chip
            tone="amber"
            title="Not in commitment/protocol.yaml and not in commitment_addendum/. A secondary analysis."
          >
            not sealed
          </Chip>
        )}
        {row.weakest_head ? (
          <Chip tone="amber" title="The lowest AUROC of the five heads.">
            weakest head
          </Chip>
        ) : null}
      </div>

      {row.auroc != null ? (
        <div className="num mt-2 text-[12px] text-muted">
          AUROC {num(row.auroc)} [{num(row.auroc_lo)}, {num(row.auroc_hi)}]
          {row.prevalence_test != null
            ? ` · prevalence ${pct(row.prevalence_test)}`
            : null}
        </div>
      ) : null}

      {row.best_classical ? (
        <div className="num text-[12px] text-muted">
          best classical: {row.best_classical.name}{" "}
          {num(row.best_classical.auroc)}
        </div>
      ) : null}
    </div>
  );
}
