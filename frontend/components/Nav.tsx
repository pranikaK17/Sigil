"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import clsx from "clsx";

/**
 * Three modes, not eleven reports.
 *
 * WHY THIS SHAPE. The sidebar used to list the screens in the order we built
 * them — "1 · Data" through "12 · Limitations" — which is the order the
 * *pipeline* runs in, not the order a judge thinks in. A judge arrives with
 * one of three questions: can I use this, how does it work, and should I
 * believe it. So the nav asks those three questions instead, and the eleven
 * evidence screens sit behind the third rather than in front of everything.
 *
 * The chain (docs/PITCH.md) is orthogonal to the mode: each screen carries its
 * own <LinkBadge n={...} />, and `link` here is only so the sidebar can show
 * it. If the two ever disagree the badge on the screen is the truth.
 */

type Screen = { href: string; label: string; link: number };
type Mode = { key: string; heading: string; blurb: string; links: Screen[] };

const MODES: Mode[] = [
  {
    key: "screening",
    heading: "Screening",
    blurb: "do the job",
    links: [
      // The front door for a non-specialist. Runs entirely from a stored
      // cohort, so it is also the one screen that cannot fail on stage.
      { href: "/screening", label: "Screening demo", link: 4 },
      { href: "/clinic", label: "Clinic — one patient", link: 4 },
      { href: "/predict", label: "Predictions", link: 4 },
      { href: "/threshold", label: "Threshold", link: 4 },
    ],
  },
  {
    key: "build",
    heading: "Build",
    blurb: "make a panel",
    links: [
      { href: "/dataset", label: "Data", link: 1 },
      { href: "/markers", label: "Marker selection", link: 2 },
      { href: "/quantum", label: "Quantum engine", link: 3 },
      { href: "/run", label: "Run training", link: 3 },
    ],
  },
  {
    key: "evidence",
    heading: "Evidence",
    blurb: "prove it",
    links: [
      { href: "/early", label: "Early detection", link: 2 },
      { href: "/envelope", label: "Sealed envelope", link: 5 },
      { href: "/scoreboard", label: "Scoreboard", link: 5 },
      { href: "/robustness", label: "Robustness", link: 5 },
      { href: "/limitations", label: "Limitations", link: 5 },
    ],
  },
];

/** Every screen the nav reaches. A route missing from here is unreachable. */
export const NAV_HREFS: string[] = ["/", ...MODES.flatMap((m) => m.links.map((l) => l.href))];

export default function Nav() {
  const path = usePathname();

  const item = (href: string, label: string, badge?: number) => (
    <Link
      key={href}
      href={href}
      className={clsx(
        "flex items-center justify-between gap-2 rounded-md px-3 py-2 text-sm transition",
        path === href
          ? "bg-slate-900 text-white"
          : "text-slate-600 hover:bg-slate-100"
      )}
    >
      <span>{label}</span>
      {badge !== undefined && (
        <span
          className={clsx(
            "shrink-0 rounded px-1 text-[10px] tabular-nums",
            path === href ? "bg-white/20 text-white" : "bg-slate-100 text-slate-400"
          )}
          title={`Link ${badge} of 5 in the argument`}
        >
          L{badge}
        </span>
      )}
    </Link>
  );

  return (
    <aside className="w-60 shrink-0 border-r border-slate-200 bg-white p-5">
      <div className="mb-6">
        <div className="text-lg font-semibold tracking-tight">Egreen Quanta</div>
        <div className="text-xs text-slate-500">SIH26139</div>
      </div>

      <nav className="space-y-5">
        <div className="space-y-0.5">{item("/", "The argument")}</div>

        {MODES.map((m) => (
          <div key={m.key}>
            <div className="mb-1.5 flex items-baseline gap-1.5 px-3">
              <span className="text-[10px] font-medium uppercase tracking-wider text-slate-400">
                {m.heading}
              </span>
              <span className="text-[10px] text-slate-300">{m.blurb}</span>
            </div>
            <div className="space-y-0.5">
              {m.links.map((l) => item(l.href, l.label, l.link))}
            </div>
          </div>
        ))}
      </nav>

      <div className="mt-8 rounded-md bg-amber-50 p-3 text-[11px] leading-relaxed text-amber-900">
        Research prototype. Not a diagnostic device.
      </div>
    </aside>
  );
}
