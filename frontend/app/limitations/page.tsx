"use client";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import type { Seal } from "@/lib/types";

/** Ships to users. Mirrors docs/limitations_page.md — keep the two in step. */
const LIMITATIONS = [
  "The dataset contains patients who already have a diagnosis. This system performs tumour-type classification, not early detection. We address early detection through risk stratification — sorting people by risk cheaply enough to screen a healthy population — not by claiming earlier diagnosis than a clinician.",
  "Gene identifiers in this dataset are anonymised, so no biological interpretation of the selected markers is possible.",
  "Selected markers are influential in the model. They are not established causes of disease.",
  "The dataset is roughly balanced. Real screening populations are not. See the prevalence analysis on the Robustness screen for what that does to positive predictive value.",
  "Quantum components ran in simulation on an exact statevector simulator, not on quantum hardware.",
  "We make no claim of quantum advantage. See the Scoreboard for the measured difference and its confidence interval.",
];

type Hardware = {
  attempted: boolean;
  completed: boolean;
  reason: string;
  note: string;
};

export default function LimitationsPage() {
  const hardware = useApi<Hardware>("/hardware");
  const seal = useApi<Seal>("/seal");

  return (
    <>
      <PageHead
        title="Limitations"
        subtitle="What this system does not do. Read this before believing anything else in the app."
      />
      <LinkBadge n={5} />

      <Card title="Egreen Quanta is a research prototype">
        <p className="text-sm leading-relaxed text-slate-700">
          It is a platform for designing biomarker panels and measuring them honestly. It
          is <strong>not a diagnostic device</strong> and has not been clinically
          validated. No output here should be used to make a clinical decision about a
          person.
        </p>
      </Card>

      <Card title="Specific limitations">
        <ul className="space-y-3">
          {LIMITATIONS.map((text) => (
            <li key={text} className="flex gap-3 text-sm leading-relaxed text-slate-700">
              <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-slate-400" />
              <span>{text}</span>
            </li>
          ))}
        </ul>
      </Card>

      <Card title="Quantum hardware" subtitle="Whether any of this ran on a real machine.">
        <Resolve call={hardware}>
          {(h) => (
            <>
              <div className="grid grid-cols-2 gap-3">
                <Stat label="Attempted" value={h.attempted ? "Yes" : "No"} />
                <Stat
                  label="Completed"
                  value={h.completed ? "Yes" : "No"}
                  hint={h.completed ? "" : h.reason}
                />
              </div>
              <p className="mt-4 rounded-md bg-slate-100 p-3 text-xs leading-relaxed text-slate-600">
                {h.note}
              </p>
            </>
          )}
        </Resolve>
      </Card>

      <Card title="Status of the seal">
        <Resolve call={seal}>
          {(s) =>
            s.published ? (
              <p className="text-sm text-slate-700">
                The protocol hash is published, so it can be shown to predate the results.
              </p>
            ) : (
              <p className="rounded-md bg-amber-50 p-3 text-sm leading-relaxed text-amber-900">
                The protocol hash has not been published to any public timestamp. It proves
                the protocol has not changed since it was sealed on {s.sealed_on}, but not
                that it existed before the results were computed. Anyone evaluating this
                work should weigh the seal accordingly.
              </p>
            )
          }
        </Resolve>
      </Card>
    </>
  );
}
