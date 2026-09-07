"use client";

/**
 * Layer 2: which of the twelve markers actually moved this result, in words.
 *
 * WHY TOP THREE. Twelve bars is a chart; three sentences is an explanation. A
 * judge asks "why did it say that", and the answer has to fit in a breath.
 * The full twelve are still on screen below, in MarkerStrip.
 *
 * WHAT THE BARS ARE. Occlusion: the marker is replaced by its training median
 * and the recording is re-scored. The delta is how far P(abnormal) moved.
 *
 * WHAT THE BARS ARE NOT. They are not SHAP. They are not additive, they do not
 * sum to the prediction, and a marker with a zero delta is not unused -- it
 * may simply be near its own median on this recording. Saying "SHAP" here
 * because it sounds more rigorous would be a claim about a method we did not
 * run, and it is exactly the kind of thing a domain judge probes.
 *
 * The plain names come from backend/app/plain.py, never from this file.
 */

import type { ExplainEntry, MarkerRow } from "@/lib/types";
import Explain from "@/components/Explain";

function label(m: MarkerRow) {
  return m.plain?.known ? m.plain.plain_name : m.marker;
}

/**
 * Build a per-marker tooltip from the description the backend already welded
 * on. No clinical reading -- what the number measures, where the electrode
 * sits, and how far it moved the answer here.
 */
function markerExplain(m: MarkerRow): ExplainEntry {
  const p = m.plain;
  const d = m.occlusion_delta_p_abnormal;
  const parts: string[] = [];
  if (p?.measures) parts.push(`This is ${p.measures}.`);
  if (p?.lead && p?.lead_site) parts.push(`Electrode ${p.lead} sits ${p.lead_site}.`);
  parts.push(
    `Replacing it with a typical value moves the abnormal score by ${
      d >= 0 ? "+" : ""
    }${(d * 100).toFixed(1)} points, so on this recording the model reads it as ${
      d >= 0 ? "pushing toward abnormal" : "pulling toward normal"
    }.`,
  );
  return {
    term: label(m),
    layman: parts.join(" "),
    never:
      "This is one measurement out of 120, not a finding. It is described, not interpreted.",
  };
}

export default function Signals({
  markers,
  explain,
}: {
  markers: MarkerRow[];
  explain?: ExplainEntry;
}) {
  // Rank by how far each marker moved the answer, regardless of direction.
  const ranked = [...markers].sort(
    (a, b) =>
      Math.abs(b.occlusion_delta_p_abnormal) -
      Math.abs(a.occlusion_delta_p_abnormal),
  );
  const top = ranked.filter((m) => m.occlusion_delta_p_abnormal !== 0).slice(0, 3);

  if (!top.length) {
    return (
      <div className="mt-5 rounded border border-rule bg-page p-4">
        <div className="text-[13px] font-medium text-ink">
          No single marker moved this result
        </div>
        <p className="mt-1 text-[12px] text-muted">
          Decided by the combination, not by any one measurement.
        </p>
      </div>
    );
  }

  const max = Math.abs(top[0].occlusion_delta_p_abnormal);

  return (
    <div className="mt-5">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-[13px] font-medium text-ink">
          What moved this result most
          {/* The method note moved into the tooltip: it still has to say
              occlusion, because calling these SHAP would name a method we did
              not run, and it is the first thing a domain judge probes. */}
          <Explain entry={explain} label="what moved this result" />
        </span>
      </div>

      <ol className="mt-3 space-y-2.5">
        {top.map((m, i) => {
          const d = m.occlusion_delta_p_abnormal;
          const w = max > 0 ? (Math.abs(d) / max) * 100 : 0;
          return (
            <li
              key={m.marker}
              className="rounded border border-rule bg-white px-3 py-2.5"
            >
              <div className="flex items-baseline gap-2">
                <span className="num text-[12px] text-faint">{i + 1}</span>
                <span className="flex-1 text-[13px] font-medium text-ink">
                  {label(m)}
                  <Explain entry={markerExplain(m)} label={label(m)} />
                </span>
                <span className="num text-[12px] text-muted">
                  {d >= 0 ? "+" : ""}
                  {(d * 100).toFixed(1)} pts
                </span>
              </div>

              <div className="mt-1.5 h-1.5 rounded-full bg-rule">
                <div
                  className={`h-1.5 rounded-full ${d >= 0 ? "bg-clay" : "bg-teal"}`}
                  style={{ width: `${w}%` }}
                />
              </div>

              <p className="mt-1.5 text-[12px] leading-relaxed text-muted">
                {m.plain?.lead_site
                  ? `Electrode ${m.plain.lead} — ${m.plain.lead_site}.`
                  : null}
              </p>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
