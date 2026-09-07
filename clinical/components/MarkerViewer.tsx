"use client";

/**
 * The slide-over that shows what the model actually reads for one subject.
 *
 * This is the voice arm's analogue of the ECG waveform viewer: look at the
 * input before you look at the answer. There is no raw audio in this dataset --
 * UCI 470 ships pre-extracted acoustic measurements, not recordings -- so the
 * honest "raw view" is the twelve numbers the model reads, each against the
 * training distribution it was fitted on.
 *
 * WHAT THE BAR IS. The subject's percentile among that fold's TRAINING
 * recordings for that one measurement. It is a reference range, not a verdict:
 * a marker at the 5th percentile is unusual, not abnormal, and no marker here
 * maps to a symptom.
 *
 * WHY THERE IS NO "USE ONLY THESE MARKERS" CONTROL. The twelve were chosen by
 * the QUBO stage on training rows before this subject was seen, and the model
 * reads all twelve. A control that dropped some would either change nothing
 * (a lie on screen) or feed the model an input it was never measured on.
 */

import { useEffect, useState } from "react";
import { X } from "lucide-react";

import { fetchApi } from "@/lib/api";
import type { ReplayInput } from "@/lib/types";

export default function MarkerViewer({
  arm,
  index,
  open,
  onClose,
  onConfirm,
}: {
  arm: string;
  index: number | null;
  open: boolean;
  onClose: () => void;
  onConfirm: (index: number) => void;
}) {
  const [data, setData] = useState<ReplayInput | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!open || index === null) return;
    setData(null);
    setErr(null);
    fetchApi<ReplayInput>("/replay/input", { arm, index }).then((r) => {
      if (r.state === "ready") setData(r.data);
      else if (r.state === "error") setErr(r.message);
      else if (r.state === "not-ready") setErr(r.needs);
      else setErr("could not read this subject");
    });
  }, [open, index, arm]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  return (
    <>
      <div
        className={`fixed inset-0 z-40 bg-ink/20 transition-opacity ${
          open ? "opacity-100" : "pointer-events-none opacity-0"
        }`}
        onClick={onClose}
      />

      <aside
        className={`fixed right-0 top-0 z-50 flex h-full w-full max-w-[560px] flex-col border-l border-rule bg-page shadow-2xl transition-transform ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
        aria-hidden={!open}
      >
        <header className="flex items-start justify-between border-b border-rule px-5 py-3">
          <div>
            <div className="text-[14px] font-semibold text-ink">
              Subject {data?.subject_id ?? ""} — what the model reads
            </div>
            <div className="text-[12px] text-muted">
              Twelve measurements, chosen from{" "}
              <span className="num">{data?.n_input?.toLocaleString() ?? "—"}</span>{" "}
              before this subject was seen.
            </div>
          </div>
          <button
            onClick={onClose}
            aria-label="close"
            className="rounded border border-rule p-1 text-muted hover:border-teal hover:text-teal"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="flex-1 overflow-y-auto px-5 py-4">
          {err ? (
            <div className="rounded border border-clay/30 bg-clay-soft p-4 text-[13px] text-clay">
              {err}
            </div>
          ) : !data ? (
            <div className="text-[13px] text-muted">Reading the values…</div>
          ) : (
            <>
              <p className="mb-3 rounded border border-rule bg-white p-3 text-[12px] leading-relaxed text-muted">
                {data.note}
              </p>

              <ol className="space-y-2.5">
                {data.markers.map((m, i) => (
                  <li
                    key={m.marker}
                    className="rounded border border-rule bg-white px-3 py-2.5"
                  >
                    <div className="flex items-baseline gap-2">
                      <span className="num w-4 shrink-0 text-[11px] text-faint">
                        {i + 1}
                      </span>
                      <span className="flex-1 text-[12px] leading-snug text-ink">
                        {m.measures ?? m.marker}
                      </span>
                      <span className="num shrink-0 text-[12px] text-muted">
                        {m.train_percentile.toFixed(0)}%
                      </span>
                    </div>

                    <div className="relative mt-1.5 h-1.5 rounded-full bg-rule">
                      {/* The training median, for reference */}
                      <div className="absolute left-1/2 top-[-2px] h-[10px] w-px bg-faint" />
                      <div
                        className="absolute top-0 h-1.5 w-1.5 rounded-full bg-teal"
                        style={{
                          left: `${Math.min(98, Math.max(0, m.train_percentile))}%`,
                        }}
                      />
                    </div>

                    <div className="num mt-1 flex items-baseline justify-between text-[10px] text-faint">
                      <span>{m.marker}</span>
                      <span>value {m.value.toFixed(3)}</span>
                    </div>
                  </li>
                ))}
              </ol>

              <p className="mt-3 text-[11px] leading-relaxed text-faint">
                The percentage is how many training subjects sit below this
                one — 50% is typical, 2% or 98% is unusual. {data.scale_note}
              </p>
            </>
          )}
        </div>

        <footer className="border-t border-rule px-5 py-3">
          <button
            disabled={!data || index === null}
            onClick={() => index !== null && onConfirm(index)}
            className="w-full rounded bg-teal px-4 py-2 text-[14px] font-medium text-white disabled:opacity-40"
          >
            Score this subject
          </button>
        </footer>
      </aside>
    </>
  );
}
