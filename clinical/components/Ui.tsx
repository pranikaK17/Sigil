"use client";

/**
 * The small pieces. Three semantic colours and no more: teal for resolved,
 * amber for indeterminate, clay for elevated concern. There is deliberately no
 * red-alarm state anywhere in this app -- the model does not diagnose, and a
 * palette that shouts would make a claim the numbers do not support.
 */

import type { ReactNode } from "react";

export type Tone = "neutral" | "teal" | "amber" | "clay";

const CHIP: Record<Tone, string> = {
  neutral: "bg-rule/60 text-muted",
  teal: "bg-teal-soft text-teal",
  amber: "bg-amber-soft text-amber",
  clay: "bg-clay-soft text-clay",
};

export function Chip({
  children,
  tone = "neutral",
  title,
}: {
  children: ReactNode;
  tone?: Tone;
  title?: string;
}) {
  return (
    <span
      title={title}
      className={`inline-block rounded px-1.5 py-0.5 text-[11px] font-medium tracking-wide ${CHIP[tone]}`}
    >
      {children}
    </span>
  );
}

export function Card({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`card rounded-lg border border-rule bg-white p-5 ${className}`}
    >
      {children}
    </div>
  );
}

/**
 * The standing disclaimer, as a quiet chip rather than a yellow banner.
 *
 * The amber bar across the top of every screen was removed on request: it
 * shouted, and it was the first thing anyone saw. What it said still has to be
 * somewhere -- this puts a probability next to a patient, and a screen that
 * does that with no disclaimer anywhere is not a trade this project should
 * make. So the words survive at full length in the tooltip, and the trigger is
 * a grey chip in the header instead of a band of colour.
 */
export function Disclaimer() {
  return (
    <span
      title={
        "Research prototype — not a diagnostic device. Nothing here is a " +
        "diagnosis, and nothing here is a claim of detecting anything sooner " +
        "than a clinician would."
      }
      className="cursor-help rounded border border-rule px-1.5 py-0.5 text-[11px] font-medium text-muted"
    >
      Research prototype
    </span>
  );
}

/** A number with its unit, lined up on the decimal point. */
export function Stat({
  label,
  value,
  hint,
}: {
  // ReactNode, not string: the label carries an (i) trigger beside it.
  label: ReactNode;
  value: ReactNode;
  hint?: string;
}) {
  return (
    <div>
      <div className="text-[11px] uppercase tracking-wide text-faint">{label}</div>
      <div className="num text-lg text-ink">{value}</div>
      {hint ? <div className="text-[12px] text-muted">{hint}</div> : null}
    </div>
  );
}

export function Note({ children }: { children: ReactNode }) {
  return <p className="mt-2 text-[13px] leading-relaxed text-muted">{children}</p>;
}

export function pct(x: number | null | undefined, digits = 1) {
  if (x === null || x === undefined || Number.isNaN(x)) return "—";
  return `${(x * 100).toFixed(digits)}%`;
}

export function num(x: number | null | undefined, digits = 4) {
  if (x === null || x === undefined || Number.isNaN(x)) return "—";
  return x.toFixed(digits);
}
