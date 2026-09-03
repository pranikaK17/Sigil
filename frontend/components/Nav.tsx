
"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import clsx from "clsx";

const LINKS = [
  { href: "/dataset", label: "1 · Data" },
  { href: "/envelope", label: "2 · Sealed Envelope" },
  { href: "/markers", label: "3 · Marker Selection" },
  { href: "/quantum", label: "4 · Quantum Engine" },
  { href: "/predict", label: "5 · Predict" },
  { href: "/threshold", label: "6 · Threshold" },
  { href: "/scoreboard", label: "7 · Scoreboard" },
  { href: "/robustness", label: "8 · Robustness" },
];

export default function Nav() {
  const path = usePathname();
  return (
    <aside className="w-60 shrink-0 border-r border-slate-200 bg-white p-5">
      <div className="mb-6">
        <div className="text-lg font-semibold tracking-tight">Egreen Quanta</div>
        <div className="text-xs text-slate-500">SIH26139</div>
      </div>
      <nav className="space-y-1">
        {LINKS.map((l) => (
          <Link
            key={l.href}
            href={l.href}
            className={clsx(
              "block rounded-md px-3 py-2 text-sm transition",
              path === l.href
                ? "bg-slate-900 text-white"
                : "text-slate-600 hover:bg-slate-100"
            )}
          >
            {l.label}
          </Link>
        ))}
      </nav>
      <div className="mt-8 rounded-md bg-amber-50 p-3 text-[11px] leading-relaxed text-amber-900">
        Research prototype. Not a diagnostic device.
      </div>
    </aside>
  );
}