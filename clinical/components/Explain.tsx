"use client";

/**
 * The (i) a non-specialist clicks when a word on this screen means nothing to
 * them.
 *
 * WHY A COMPONENT AND NOT A `title=` ATTRIBUTE. A native tooltip does not
 * appear on touch, cannot be styled, and takes about a second to show -- which
 * is a second of a judge looking confused. This one opens on hover, on focus
 * and on tap, and closes on Escape.
 *
 * WHERE THE WORDS COME FROM. `/api/clinical/vocabulary`, never this file. Two
 * reasons. Both apps show the same terms, and a sentence written twice drifts.
 * And ml/tests/test_clinical_app.py scans clinical/ for claims this dataset
 * cannot support -- copy that lives in the backend is checked once, at its
 * source, instead of in every card that quotes it.
 *
 * Each entry carries a `never` line where there is one. The misreading is
 * usually the reader's first guess, so naming it is the useful half.
 */

import { useEffect, useId, useRef, useState } from "react";
import type { ExplainEntry } from "@/lib/types";

export default function Explain({
  entry,
  label,
}: {
  entry?: ExplainEntry;
  /** Overrides the term as the visible trigger label. */
  label?: string;
}) {
  const [open, setOpen] = useState(false);
  const wrap = useRef<HTMLSpanElement>(null);
  const id = useId();

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    const onDown = (e: MouseEvent) => {
      if (!wrap.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onDown);
    };
  }, [open]);

  // No entry means the backend does not describe this term. Render nothing
  // rather than an (i) that opens an empty box.
  if (!entry) return null;

  return (
    <span
      ref={wrap}
      className="relative inline-block align-middle"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        aria-label={`What does ${label ?? entry.term} mean?`}
        aria-expanded={open}
        aria-describedby={open ? id : undefined}
        onClick={() => setOpen((v) => !v)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        className="ml-1 inline-flex h-[15px] w-[15px] items-center justify-center rounded-full border border-rule text-[10px] font-semibold leading-none text-muted transition-colors hover:border-teal hover:text-teal focus:border-teal focus:text-teal focus:outline-none"
      >
        i
      </button>

      {open ? (
        <span
          id={id}
          role="tooltip"
          className="absolute left-1/2 top-[calc(100%+6px)] z-30 w-[280px] -translate-x-1/2 rounded-lg border border-rule bg-white p-3 text-left shadow-lg"
        >
          <span className="block text-[12px] font-semibold text-ink">
            {entry.term}
          </span>
          <span className="mt-1 block text-[12px] leading-relaxed text-muted">
            {entry.layman}
          </span>
          {entry.never ? (
            <span className="mt-1.5 block border-t border-rule pt-1.5 text-[12px] leading-relaxed text-amber">
              {entry.never}
            </span>
          ) : null}
        </span>
      ) : null}
    </span>
  );
}
