"use client";

/**
 * The three clinical routes, and what each one honestly is.
 *
 * They are NOT three of the same thing, and the nav says so rather than
 * implying parity:
 *
 *   /            ECG  — the only arm that scores raw new input live, because
 *                       it is the only arm with an exported model bundle.
 *   /parkinsons  Voice — a real screening task with healthy controls, but a
 *                       REPLAY of stored predictions.
 *   /cancer      Genes — the same pipeline on a completely different kind of
 *                       measurement. Its task is saturated and it has no
 *                       healthy controls at all, so it demonstrates that the
 *                       method transfers and must never look like a cancer
 *                       test. The sub-label says "method", not "risk".
 */

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, AudioLines, Dna } from "lucide-react";

const ROUTES = [
  { href: "/", label: "ECG", sub: "live", icon: Activity },
  { href: "/parkinsons", label: "Voice", sub: "replay", icon: AudioLines },
  { href: "/cancer", label: "Genes", sub: "method", icon: Dna },
];

export default function ArmNav() {
  const path = usePathname();
  return (
    <nav className="no-print flex items-center gap-1">
      {ROUTES.map((r) => {
        const active = path === r.href;
        const Icon = r.icon;
        return (
          <Link
            key={r.href}
            href={r.href}
            className={`flex items-center gap-1.5 rounded border px-2.5 py-1 text-[12px] ${
              active
                ? "border-teal bg-teal-soft/40 font-medium text-teal"
                : "border-rule text-muted hover:border-teal hover:text-teal"
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            {r.label}
            <span className="text-[10px] text-faint">{r.sub}</span>
          </Link>
        );
      })}
    </nav>
  );
}
