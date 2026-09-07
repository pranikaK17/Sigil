"use client";

/**
 * The slide-over that shows the actual 12-lead ECG before it is scored.
 *
 * WHY IT SLIDES IN FROM THE RIGHT. A clinician wants to look at the trace
 * without leaving the workup they are in the middle of. The panel is an
 * overlay, the page underneath keeps its state, and closing it changes
 * nothing.
 *
 * WHAT IT DOES NOT DO -- and why the "pick and choose which leads to use"
 * ask cannot be honoured. All 120 features are computed from all 12 leads,
 * and the 12-marker panel that the model reads was fixed by the QUBO stage
 * before any recording was seen (it is sealed). A control that let a user
 * drop leads would either do nothing to the result (a lie on screen) or feed
 * the model an input the pipeline was never measured on (a number with no
 * evidence behind it -- CLAUDE.md rule 5). So this panel is preview and
 * confirm: look at the whole recording, then score the whole recording. The
 * lead toggles here only change what YOU see, and the panel says so.
 *
 * The traces come from /api/live/waveform/<id>, which reads the recording
 * through the pipeline's own WFDB reader and scores nothing.
 */

import { useEffect, useMemo, useState } from "react";
import { X } from "lucide-react";
import { fetchApi } from "@/lib/api";
import type { Waveform } from "@/lib/types";

// The standard order to read a 12-lead in: the six limb leads, then the six
// chest leads. This is the display grid, not the model's feature order.
const GRID = [
  ["I", "AVR", "V1", "V4"],
  ["II", "AVL", "V2", "V5"],
  ["III", "AVF", "V3", "V6"],
];

function LeadTrace({
  name,
  samples,
  fs,
  dim,
}: {
  name: string;
  samples: number[];
  fs: number;
  dim: boolean;
}) {
  // 10 s of ECG at 100 Hz. Draw at a fixed viewBox and let the browser scale.
  const W = 300;
  const H = 90;
  const path = useMemo(() => {
    if (!samples.length) return "";
    // Fixed vertical scale: 1 mV = 28 px, centred. A per-lead autoscale would
    // make a flat lead look as dramatic as a real deflection.
    const mid = H / 2;
    const yFor = (mv: number) => mid - mv * 28;
    const step = W / (samples.length - 1);
    return samples
      .map((mv, i) => `${i === 0 ? "M" : "L"}${(i * step).toFixed(1)},${yFor(mv).toFixed(1)}`)
      .join(" ");
  }, [samples]);

  return (
    <div className="rounded border border-rule bg-white p-2">
      <div className="flex items-baseline justify-between">
        <span className="text-[11px] font-semibold text-ink">{name}</span>
        <span className="text-[10px] text-faint">{(samples.length / fs).toFixed(0)}s</span>
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="mt-1 w-full"
        preserveAspectRatio="none"
        role="img"
        aria-label={`lead ${name}`}
      >
        {/* 1 mV reference marks, top and bottom */}
        <line x1="0" y1={H / 2} x2={W} y2={H / 2} stroke="#e7e5e4" strokeWidth="0.5" />
        <path
          d={path}
          fill="none"
          stroke={dim ? "#a8a29e" : "#0f766e"}
          strokeWidth="1"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
    </div>
  );
}

export default function EcgViewer({
  ecgId,
  open,
  onClose,
  onConfirm,
}: {
  ecgId: string | null;
  open: boolean;
  onClose: () => void;
  onConfirm: (id: string) => void;
}) {
  const [wave, setWave] = useState<Waveform | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [hidden, setHidden] = useState<Set<string>>(new Set());

  useEffect(() => {
    if (!open || !ecgId) return;
    setWave(null);
    setErr(null);
    setHidden(new Set());
    fetchApi<Waveform>(`/live/waveform/${ecgId}`).then((r) => {
      if (r.state === "ready") setWave(r.data);
      else if (r.state === "error") setErr(r.message);
      else if (r.state === "not-ready") setErr(r.needs);
      else setErr("could not load the recording");
    });
  }, [open, ecgId]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const traceFor = (name: string) => {
    if (!wave) return [];
    const i = wave.leads.indexOf(name);
    return i >= 0 ? wave.traces[i] : [];
  };

  const toggle = (name: string) =>
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });

  return (
    <>
      {/* Scrim */}
      <div
        className={`fixed inset-0 z-40 bg-ink/20 transition-opacity ${
          open ? "opacity-100" : "pointer-events-none opacity-0"
        }`}
        onClick={onClose}
      />

      {/* Panel */}
      <aside
        className={`fixed right-0 top-0 z-50 flex h-full w-full max-w-[640px] flex-col border-l border-rule bg-page shadow-2xl transition-transform ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
        aria-hidden={!open}
      >
        <header className="flex items-center justify-between border-b border-rule px-5 py-3">
          <div>
            <div className="text-[14px] font-semibold text-ink">
              Recording {ecgId} — 12-lead ECG
            </div>
            <div className="text-[12px] text-muted">
              Look before you score. This is the whole recording.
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
          ) : !wave ? (
            <div className="text-[13px] text-muted">Reading the recording…</div>
          ) : (
            <>
              {/* The "which leads to use" question, answered up front. */}
              <p className="mb-3 rounded border border-rule bg-white p-3 text-[12px] leading-relaxed text-muted">
                Every lead feeds the model, and the 12 markers it reads were
                fixed before any recording was seen. The toggles below only
                change what you see here.
              </p>

              <div className="mb-3 flex flex-wrap gap-1.5">
                {wave.leads.map((name) => (
                  <button
                    key={name}
                    onClick={() => toggle(name)}
                    className={`rounded border px-2 py-0.5 text-[11px] font-medium ${
                      hidden.has(name)
                        ? "border-rule text-faint line-through"
                        : "border-teal/40 bg-teal-soft/40 text-teal"
                    }`}
                  >
                    {name}
                  </button>
                ))}
              </div>

              <div className="space-y-2">
                {GRID.map((row, r) => (
                  <div key={r} className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    {row.map((name) => (
                      <LeadTrace
                        key={name}
                        name={name}
                        samples={traceFor(name)}
                        fs={wave.fs}
                        dim={hidden.has(name)}
                      />
                    ))}
                  </div>
                ))}
              </div>

              <p className="mt-3 text-[11px] text-faint">
                Fixed scale, 1 mV = the height of the centre gap. {wave.units},{" "}
                {wave.fs} Hz, {(wave.n_samples / wave.fs).toFixed(0)} s.
              </p>
            </>
          )}
        </div>

        <footer className="border-t border-rule px-5 py-3">
          <button
            disabled={!wave || !ecgId}
            onClick={() => ecgId && onConfirm(ecgId)}
            className="w-full rounded bg-teal px-4 py-2 text-[14px] font-medium text-white disabled:opacity-40"
          >
            Score this recording
          </button>
        </footer>
      </aside>
    </>
  );
}
