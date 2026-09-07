/**
 * The five-link chain, and the badge that puts a screen's link number on it.
 *
 * WHY THIS EXISTS. The platform has eleven evidence screens, each answering
 * "what did our experiment measure?". Read one at a time they are eleven
 * reports. They are actually five links in one argument about screening, and a
 * judge cannot see that unless every screen says which link it is.
 *
 * `docs/PITCH.md` is the source of truth for the wording and for every number
 * quoted here. Change it there first. Nothing in this file may state a
 * measured value that PITCH.md's claims registry does not carry, and any
 * number added here must gain a row in ml/tests/test_claims_consistency.py.
 */

import Link from "next/link";

export type ChainLink = {
  n: number;
  /** The question the link answers, as a judge would ask it. */
  question: string;
  /** Our answer, in one line. */
  answer: string;
  /** The screen that proves it. */
  href: string;
  hrefLabel: string;
  /** The measured backing, with its arm named. Never a number without its arm. */
  evidence: string;
  flagship?: boolean;
};

export const CHAIN: ChainLink[] = [
  {
    n: 1,
    question: "Screening needs a cheap test",
    answer: "12 markers, not 20,531.",
    href: "/dataset",
    hrefLabel: "the data",
    evidence: "12 from 20,531 on the gene arm; 12 from 120 on the ECG arm.",
  },
  {
    n: 2,
    question: "A panel must not fail together",
    answer:
      "The markers are chosen so their errors are uncorrelated — portfolio selection, applied to diagnostics.",
    href: "/markers",
    hrefLabel: "marker selection",
    evidence:
      "3.4x fewer patients where the whole panel fails at once, on the gene arm. The effect shrinks as the candidate pool shrinks: 1.5x on the ECG arm, 1.2x on the voice arm.",
    flagship: true,
  },
  {
    n: 3,
    question: "Quantum similarity must be affordable",
    answer: "One circuit evaluation per patient, not one per pair.",
    href: "/quantum",
    hrefLabel: "the quantum engine",
    evidence:
      "801 evaluations against 384,480 on the gene arm (480x); 12,722 against 50,888,000 on the ECG arm (4,000x).",
  },
  {
    n: 4,
    question: "A screening tool must know when to shut up",
    answer:
      "Calibrated probabilities, and an explicit refusal to answer when the patient resembles nothing in training.",
    href: "/clinic",
    hrefLabel: "the clinic",
    evidence:
      "Sealed coverage target 0.90. In screening a confident wrong answer is worse than no answer — false reassurance sends someone home.",
  },
  {
    n: 5,
    question: "None of it counts unless it is trustworthy",
    answer:
      "A protocol sealed before the results, which returned a null and is reported as one.",
    href: "/envelope",
    hrefLabel: "the sealed envelope",
    evidence:
      "Leakage controls on every arm, and a demo provably running the measured model.",
  },
];

export function chainLink(n: number): ChainLink {
  const found = CHAIN.find((l) => l.n === n);
  // Fail loudly rather than rendering a blank badge: a screen with the wrong
  // link number is worse than a screen with none.
  if (!found) throw new Error(`no chain link ${n}; the chain has 5`);
  return found;
}

/**
 * "Link 2 of 5 · a panel must not fail together", linking home to the chain.
 * Put it directly under <PageHead> on every screen.
 */
export default function LinkBadge({ n }: { n: number }) {
  const l = chainLink(n);
  return (
    <Link
      href="/"
      className="mb-5 inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] text-slate-600 transition hover:border-slate-300 hover:bg-slate-50"
    >
      <span className="rounded-full bg-slate-900 px-1.5 py-0.5 font-medium tabular-nums text-white">
        Link {l.n} of 5
      </span>
      <span>{l.question.toLowerCase()}</span>
      {l.flagship && (
        <span className="rounded bg-amber-100 px-1.5 py-0.5 font-medium text-amber-900">
          the flagship
        </span>
      )}
    </Link>
  );
}
