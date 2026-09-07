"use client";

/**
 * Layer 1: what a non-technical reader reads first, and may read only.
 *
 * THREE LAYERS, NOT ONE NUMBER. A judge with no ML background reads "0.374" as
 * noise. So the screen is ordered: the sentence, then why, then the numbers --
 * each one a step further in, none of them hidden.
 *
 * WHAT THIS COMPONENT DOES NOT DO.
 *
 * It does not compute the sentence. Every word comes from `w.headline`, which
 * backend/app/plain.py derives from `decision` and `clinical_tier`. Wording
 * chosen in a component is wording the other app cannot see, and this project
 * has two apps rendering the same workup.
 *
 * It does not replace the probability. `p_abnormal` is rendered right here,
 * beside the sentence. Advice to "skip the 0.847, nobody knows what it means"
 * is half right -- lead with the sentence -- and half a trap: removing the
 * number is exactly how the sealed tier and the clinical tier stopped being
 * reconcilable with calibration.json, which was the Day 6 bug.
 *
 * It does not shout. There is no red state in this app on purpose (see Ui.tsx):
 * the model does not diagnose, and a palette that alarms makes a claim the
 * numbers do not support. Clay is as loud as it gets.
 */

import type { Headline as HeadlineData, Workup } from "@/lib/types";
import type { Tone } from "@/components/Ui";
import { pct } from "@/components/Ui";

const TONE: Record<HeadlineData["key"], Tone> = {
  low_concern: "teal",
  indeterminate: "amber",
  abstain: "amber",
  high_concern: "clay",
};

// The dot is the traffic light, in this app's register. Deliberately a small
// calm disc rather than a filled alarm banner.
const DOT: Record<Tone, string> = {
  teal: "bg-teal",
  amber: "bg-amber",
  clay: "bg-clay",
  neutral: "bg-rule",
};

const FRAME: Record<Tone, string> = {
  teal: "border-teal/30 bg-teal-soft/40",
  amber: "border-amber/30 bg-amber-soft",
  clay: "border-clay/30 bg-clay-soft",
  neutral: "border-rule bg-page",
};

const TEXT: Record<Tone, string> = {
  teal: "text-teal",
  amber: "text-amber",
  clay: "text-clay",
  neutral: "text-ink",
};

export default function Headline({ w }: { w: Workup }) {
  const h = w.headline;
  // No headline means an older backend. Say nothing rather than invent the
  // sentence here -- a second copy of this wording is a copy that will drift.
  if (!h) return null;

  const tone = TONE[h.key] ?? "neutral";

  return (
    <div className={`rounded-lg border p-5 ${FRAME[tone]}`}>
      <div className="flex items-start gap-3">
        <span
          className={`mt-1.5 h-3 w-3 shrink-0 rounded-full ${DOT[tone]}`}
          aria-hidden
        />
        <div className="flex-1">
          {/* The one sentence. Everything else on this screen supports it. */}
          <p className={`text-[19px] font-semibold leading-snug ${TEXT[tone]}`}>
            {h.verdict}
          </p>

          {/* Layer 2, in one line: why the system says that. */}
          <p className="mt-2 text-[14px] leading-relaxed text-ink">
            {h.because}
          </p>

          {/* What happens next, in the reader's terms. */}
          <p className="mt-1.5 text-[14px] leading-relaxed text-muted">
            {h.next}
          </p>

          {/* The number, kept in view rather than hidden behind the words. */}
          <div className="mt-4 flex flex-wrap items-baseline gap-x-6 gap-y-1 border-t border-rule/70 pt-3">
            <span className="num text-[13px] text-muted">
              Chance this recording is abnormal:{" "}
              <strong className="text-ink">{pct(w.p_abnormal)}</strong>
            </span>
            <span className="num text-[13px] text-muted">
              The model{" "}
              <strong className="text-ink">
                {w.decision === "abstain" ? "declined to answer" : "answered"}
              </strong>
            </span>
          </div>

          {/* `h.caveat` is deliberately NOT rendered here. It restates the
              Disclaimer bar, which is pinned to the top of every screen and
              visible without scrolling. Repeating it on each card was clutter;
              dropping the bar as well would leave a medical demo with no
              disclaimer anywhere at all. The sentence stays in the payload,
              for the printable report. */}
        </div>
      </div>
    </div>
  );
}
