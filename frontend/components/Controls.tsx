"use client";
import clsx from "clsx";
import { useArm } from "@/lib/arm";

export function Select({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <label className="flex items-center gap-2 text-xs text-slate-500">
      {label}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900 focus:border-slate-500 focus:outline-none"
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
}

/** The dataset switcher. Every route below it takes ?arm=, so this re-runs the page. */
export function ArmSwitcher() {
  const { arm, setArm, arms } = useArm();
  if (arms.length === 0) return null;

  return (
    <div className="flex items-center gap-1 rounded-lg border border-slate-200 bg-white p-1">
      {arms.map((a) => (
        <button
          key={a.arm}
          onClick={() => setArm(a.arm)}
          className={clsx(
            "rounded-md px-3 py-1.5 text-xs transition",
            a.arm === arm
              ? "bg-slate-900 text-white"
              : "text-slate-600 hover:bg-slate-100"
          )}
        >
          {a.label}
        </button>
      ))}
    </div>
  );
}

export function FoldPicker({
  fold,
  setFold,
  nFolds,
}: {
  fold: number;
  setFold: (f: number) => void;
  nFolds: number;
}) {
  return (
    <div className="flex items-center gap-1">
      <span className="mr-1 text-xs text-slate-500">Fold</span>
      {Array.from({ length: nFolds }, (_, k) => (
        <button
          key={k}
          onClick={() => setFold(k)}
          className={clsx(
            "h-7 w-7 rounded-md text-xs tabular-nums transition",
            k === fold
              ? "bg-slate-900 text-white"
              : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-100"
          )}
        >
          {k}
        </button>
      ))}
    </div>
  );
}

/**
 * Page header with the controls that drive the screen.
 *
 * `arms={false}` for a screen whose data is fixed to one arm. Showing a
 * switcher over a single-arm artifact invites the judge to change the arm and
 * see the same numbers, which reads as a bug or, worse, as a claim that those
 * numbers hold everywhere. Such a screen must name its own arm in `strapline`.
 */
export function PageHead({
  title,
  subtitle,
  children,
  arms = true,
  strapline,
}: {
  title: string;
  subtitle?: string;
  children?: React.ReactNode;
  arms?: boolean;
  strapline?: string;
}) {
  const { current } = useArm();
  const line = arms
    ? current &&
      `Arm ${current.arm} · ${current.task} · ${current.n_folds} folds · ${current.n_models} models`
    : strapline;
  return (
    <div className="mb-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
          {subtitle && <p className="mt-1 text-sm text-slate-600">{subtitle}</p>}
        </div>
        {arms && <ArmSwitcher />}
      </div>
      {line && <p className="mt-2 text-xs text-slate-400">{line}</p>}
      {children && <div className="mt-4 flex flex-wrap items-center gap-4">{children}</div>}
    </div>
  );
}
