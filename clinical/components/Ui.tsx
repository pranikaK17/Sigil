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

/** The line that is on screen at all times, without scrolling. */
export function Disclaimer() {
  return (
    <div className="border-b border-amber/20 bg-amber-soft px-5 py-2 text-[13px] text-amber">
      <strong className="font-semibold">Research prototype — not a diagnostic device.</strong>{" "}
      Nothing here is a diagnosis, and nothing here is a claim of detecting
      anything sooner than a clinician would.
    </div>
  );
}

/** A number with its unit, lined up on the decimal point. */
export function Stat({
  label,
  value,
  hint,
}: {
  label: string;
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
