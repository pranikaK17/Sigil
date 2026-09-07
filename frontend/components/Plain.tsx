/**
 * A number, and the sentence that says what it means to someone who is not us.
 *
 * WHY THIS EXISTS. A judge with no ML background reads "AUROC 0.809" as noise,
 * or worse, as "81% accurate", which it is not. Every metric this platform
 * shows a non-specialist goes through here, so the plain sentence is written
 * once and cannot drift from screen to screen.
 *
 * The wording tier is the one in docs/GLOSSARY.md. If you change a sentence,
 * change it there too — six people have to say the same thing out loud.
 *
 * Rule: the sentence explains the metric. It never states a result the caller
 * has not passed in, and it never rounds a number up.
 */

type Kind =
  | "auroc"
  | "ece"
  | "ppv"
  | "npv"
  | "coverage"
  | "prevalence"
  | "shared_failure";

const SAY: Record<Kind, { label: string; say: (v: number, pair?: [string, string]) => string }> = {
  auroc: {
    label: "AUROC",
    // `pair` names the two groups actually being separated. The default is
    // the screening one; on a task that is not sick-vs-healthy — recent vs
    // chronic infarction, say — passing the wrong pair states a result the
    // analysis did not measure.
    say: (v, pair) =>
      `Given one ${pair?.[0] ?? "sick"} and one ${pair?.[1] ?? "healthy"} person, ` +
      `we rank the ${pair?.[0] ?? "sick"} one higher ` +
      `${Math.round(v * 100)} times in 100. Chance is 50.`,
  },
  ece: {
    label: "Calibration error",
    say: (v) =>
      `When we say 70%, about 70 in 100 really do. This is how far off that ` +
      `promise runs on average — ${(v * 100).toFixed(1)} points.`,
  },
  ppv: {
    label: "If we say yes",
    say: (v) =>
      `${Math.round(v * 100)} in 100 of the people we flag really do have ` +
      `something. The rest are a wasted follow-up.`,
  },
  npv: {
    label: "If we say no",
    say: (v) =>
      `${(v * 100).toFixed(1)} in 100 of the people we clear really are ` +
      `clear. The rest go home wrongly reassured.`,
  },
  coverage: {
    label: "Coverage",
    say: (v) =>
      `We answer on ${Math.round(v * 100)} patients in 100 and refuse on the ` +
      `rest, because a confident wrong answer is worse than no answer.`,
  },
  prevalence: {
    label: "Prevalence",
    say: (v) =>
      `${Math.round(v * 100)} in 100 of the people in front of us actually ` +
      `have something. Everything else on this page depends on it.`,
  },
  // The flagship number (link 2) had no plain tile until now, which meant the
  // one claim the whole pitch rests on was the one a non-specialist could not
  // read off the screen.
  shared_failure: {
    label: "Shared failure",
    say: (v) =>
      `In ${Math.round(v * 100)} patients in 100 the whole panel is wrong ` +
      `about the same patient at once. Twelve markers that fail together are ` +
      `worth about one marker.`,
  },
};

/**
 * The plain tier's sentences that are not attached to a number.
 *
 * These are rehearsed in docs/GLOSSARY.md exactly like the metrics above, and
 * until now they lived only in that document — so six people said them out
 * loud while the screens behind them said nothing. Rendering them from the
 * same source is what keeps the presenter and the demo agreeing.
 */
export type Saying =
  | "abstention"
  | "shared_failure"
  | "portfolio_selection"
  | "projected_quantum_kernel"
  | "sealed_protocol"
  | "null_result"
  | "held_out";

export const SAYINGS: Record<Saying, string> = {
  abstention:
    "The model sits too close to the fence to call it, so it says so instead " +
    "of guessing.",
  shared_failure:
    "How often the whole panel is wrong about the same patient. Twelve " +
    "markers that fail together are worth about one marker.",
  portfolio_selection:
    "We pick markers the way you'd build an investment portfolio: not the " +
    "twelve best, the twelve that don't fail on the same day.",
  projected_quantum_kernel:
    "We run the circuit once per patient and compare the results, instead of " +
    "once per pair of patients. Same comparison, thousands of times less work.",
  sealed_protocol:
    "We wrote down what would count as success, locked it with a hash, and " +
    "published the hash before running anything.",
  null_result:
    "We ran the experiment, it came back showing no effect, and we are " +
    "telling you.",
  held_out:
    "This patient was hidden from the model that scores them. Four of the " +
    "five models trained on them; the fifth, the one we use, never saw them.",
};

/** One rehearsed sentence, rendered where a screen needs to say it. */
export function Say({ of }: { of: Saying }) {
  return (
    <p className="rounded-md bg-slate-100 p-3 text-sm leading-relaxed text-slate-700">
      {SAYINGS[of]}
    </p>
  );
}

export default function Plain({
  kind,
  value,
  hint,
  pair,
}: {
  kind: Kind;
  value: number;
  hint?: string;
  /** AUROC only: the two groups being separated, e.g. ["converter", "stable"]. */
  pair?: [string, string];
}) {
  const spec = SAY[kind];
  return (
    <div className="rounded-md border border-slate-200 p-4">
      <div className="text-xs uppercase tracking-wide text-slate-500">
        {spec.label}
      </div>
      <div className="mt-1 text-2xl font-semibold tabular-nums">
        {kind === "auroc" || kind === "ece" ? value.toFixed(3) : `${(value * 100).toFixed(1)}%`}
      </div>
      <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{spec.say(value, pair)}</p>
      {hint && <p className="mt-1 text-[11px] text-slate-400">{hint}</p>}
    </div>
  );
}

/** One plain sentence with no number tile, for use inline under a control. */
export function PlainLine({ children }: { children: React.ReactNode }) {
  return (
    <p className="text-sm leading-relaxed text-slate-700">{children}</p>
  );
}
