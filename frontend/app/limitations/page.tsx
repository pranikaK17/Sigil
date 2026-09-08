"use client";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { useArm } from "@/lib/arm";
import type { Seal } from "@/lib/types";

/** Ships to users. Mirrors docs/limitations_page.md — keep the two in step. */
const LIMITATIONS = [
  "The dataset contains patients who already have a diagnosis. This system performs tumour-type classification, not early detection. We address early detection through risk stratification — sorting people by risk cheaply enough to screen a healthy population — not by claiming earlier diagnosis than a clinician.",
  "Gene identifiers in this dataset are anonymised, so no biological interpretation of the selected markers is possible.",
  "Selected markers are influential in the model. They are not established causes of disease.",
  "The dataset is roughly balanced. Real screening populations are not. See the prevalence analysis on the Robustness screen for what that does to positive predictive value.",
  "Every result on this platform was produced in exact statevector simulation. The kernel circuit itself was separately run on a real IBM quantum computer to confirm it behaves the same way there, and it matched to within the machine's own noise — but that check covered 8 recordings and produced no score, so no number reported here came off a quantum computer.",
  "We make no claim of quantum advantage. See the Scoreboard for the measured difference and its confidence interval.",
];

type Hardware = {
  attempted: boolean;
  completed: boolean;
  /** Present only when the run did not complete. */
  reason?: string;
  note?: string;
  /** Present only on a completed run. */
  backend?: string;
  job_id?: string;
  n_patients?: number;
  shots?: number;
  circuit_depth_logical?: number;
  circuit_depth_transpiled?: number;
  mean_abs_difference?: number;
  max_abs_difference?: number;
  shot_noise?: number;
  fraction_within_3_shot_noise?: number;
  error_mitigation?: string;
  claim?: string;
};

export default function LimitationsPage() {
  const { arm } = useArm();
  const hardware = useApi<Hardware>("/hardware", { arm });
  const seal = useApi<Seal>("/seal");

  return (
    <>
      <PageHead
        title="Limitations"
        subtitle="What this system does not do. Read this before believing anything else in the app."
      />
      <LinkBadge n={5} />

      <Card title="Sigil is a research prototype">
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

      <Card title="Quantum hardware" subtitle="Whether THIS arm ran on a real machine.">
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

              {!h.attempted && (
                <p className="mt-4 rounded-md bg-slate-100 p-3 text-xs leading-relaxed text-slate-600">
                  {h.reason}
                </p>
              )}

              {h.completed && (
                <>
                  {/* The device and the job ID, so the run is checkable rather
                      than asserted. */}
                  <div className="mt-3 grid grid-cols-2 gap-3">
                    <Stat label="Device" value={h.backend ?? "—"} />
                    <Stat label="Job ID" value={h.job_id ?? "—"} />
                    <Stat
                      label="Recordings"
                      value={h.n_patients ?? "—"}
                      hint={`${h.shots ?? "—"} shots, no error mitigation`}
                    />
                    <Stat
                      label="Circuit depth"
                      value={
                        h.circuit_depth_logical != null && h.circuit_depth_transpiled != null
                          ? `${h.circuit_depth_logical} → ${h.circuit_depth_transpiled}`
                          : "—"
                      }
                      hint="after transpiling onto the device"
                    />
                    <Stat
                      label="Mean |hardware − simulator|"
                      value={h.mean_abs_difference?.toFixed(4) ?? "—"}
                      hint={`shot noise ${h.shot_noise?.toFixed(4) ?? "—"}`}
                    />
                    <Stat
                      label="Within 3× shot noise"
                      value={
                        h.fraction_within_3_shot_noise != null
                          ? `${(h.fraction_within_3_shot_noise * 100).toFixed(1)}%`
                          : "—"
                      }
                      hint={`worst ${h.max_abs_difference?.toFixed(4) ?? "—"}`}
                    />
                  </div>

                  {/* The whole point of the card. A completed run is the
                      sentence people over-read, so the limit is stated on the
                      same screen as the result, not a click away. */}
                  <p className="mt-4 rounded-md bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
                    This validated the <strong>circuit</strong>, not the results. It ran{" "}
                    {h.n_patients ?? "a handful of"} unlabelled recordings and produced no
                    score. Every AUROC, confidence interval and sealed comparison on this
                    platform is simulated. &ldquo;The circuit was validated on hardware&rdquo;
                    is true; &ldquo;the results were produced on hardware&rdquo; is not.
                  </p>
                </>
              )}

              {(h.note ?? h.claim) && (
                <p className="mt-3 rounded-md bg-slate-100 p-3 text-xs leading-relaxed text-slate-600">
                  {h.note ?? h.claim}
                </p>
              )}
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
