"use client";
/**
 * "Do you actually detect disease early?" — answered with two experiments,
 * one positive and one null, on the same screen and at the same weight.
 *
 * The null is not an appendix. It is the evidence that the positive result
 * means something: it is what a result looks like when the age control fails,
 * and without it nobody should believe the first panel.
 */
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import { PageHead } from "@/components/Controls";
import LinkBadge from "@/components/LinkBadge";
import Plain from "@/components/Plain";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import type { EarlyDetection } from "@/lib/types";

export default function EarlyPage() {
  const call = useApi<EarlyDetection>("/early");
  return (
    <>
      <PageHead
        title="Early detection"
        subtitle="Two experiments on held-out records. One worked. One did not, and that one is why you can believe the first."
        arms={false}
        strapline={
          call.state === "ready"
            ? `Arm ${call.data.arm} · ${call.data.dataset} · secondary and NOT sealed`
            : undefined
        }
      />
      <LinkBadge n={2} />

      <Resolve call={call}>
        {(d) => {
          const s = d.staging;
          const l = d.lead_time;
          const best = s.models[0];
          const age = s.models.find((m) => m.name === "age_only")!;
          const quantum = s.models.find((m) => m.name === "quantum_svm_trained")!;
          return (
            <>
              <Card title="Before either result: what these are not">
                <p className="text-sm leading-relaxed text-slate-700">{d.provenance}</p>
                <p className="mt-3 rounded-md bg-amber-50 p-3 text-sm leading-relaxed text-amber-900">
                  {d.reporting_rule}
                </p>
              </Card>

              <Card
                title="1 · Recent infarction vs chronic — a positive result"
                subtitle={s.task}
              >
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <Stat label="Records" value={s.n_records.toLocaleString()} hint={`${s.n_patients.toLocaleString()} patients`} />
                  <Stat label="Recent" value={s.n_early} hint="Stadium I, I-II, II" />
                  <Stat label="Chronic" value={s.n_late.toLocaleString()} hint="Stadium II-III, III" />
                  <Stat label="Best model" value={best.mean_auroc_across_folds.toFixed(3)} hint={best.name} />
                </div>

                <div className="mt-4 overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
                      <tr>
                        <th className="py-2 pr-3">Model</th>
                        <th className="py-2 pr-3">Mean AUROC</th>
                        <th className="py-2 pr-3">Pooled 95% CI</th>
                        <th className="py-2 pr-3">Per fold</th>
                      </tr>
                    </thead>
                    <tbody>
                      {s.models.map((m) => (
                        <tr
                          key={m.name}
                          className={`border-t border-slate-100 ${
                            m.name === "age_only" ? "bg-amber-50" : ""
                          }`}
                        >
                          <td className="py-1.5 pr-3">{m.name}</td>
                          <td className="py-1.5 pr-3 tabular-nums font-medium">
                            {m.mean_auroc_across_folds.toFixed(4)}
                          </td>
                          <td className="py-1.5 pr-3 tabular-nums text-slate-600">
                            {m.pooled_auroc_lo !== null && m.pooled_auroc_hi !== null
                              ? `[${m.pooled_auroc_lo.toFixed(3)}, ${m.pooled_auroc_hi.toFixed(3)}]`
                              : "—"}
                          </td>
                          <td className="py-1.5 pr-3 tabular-nums text-xs text-slate-500">
                            {m.auroc_per_fold.map((v) => (v === null ? "—" : v.toFixed(3))).join("  ")}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="mt-4 rounded-md bg-emerald-50 p-3 text-sm leading-relaxed text-emerald-900">
                  <strong>This is not age.</strong> Age alone scores{" "}
                  {age.mean_auroc_across_folds.toFixed(4)} — chance — and the two groups
                  have the same median age, {s.age_control.median_age_early} against{" "}
                  {s.age_control.median_age_late}.
                </div>
                <p className="mt-2 text-xs leading-relaxed text-slate-500">
                  {s.age_control.statement}
                </p>
                <p className="mt-3 rounded-md bg-slate-100 p-3 text-xs leading-relaxed text-slate-600">
                  <strong>Where the quantum arm lands.</strong>{" "}
                  {quantum.name} scores {quantum.mean_auroc_across_folds.toFixed(4)},
                  and plain logistic regression on the same twelve markers scores{" "}
                  {best.mean_auroc_across_folds.toFixed(4)}. Same pattern as the main
                  comparison: the panel is what carries the result, not the kernel.
                </p>
                <p className="mt-3 text-xs leading-relaxed text-slate-500">
                  {s.exclusions.statement}
                </p>
              </Card>

              <Card
                title="2 · Do we flag people before a cardiologist would? — a null"
                subtitle={l.task}
              >
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <Stat label="Converters" value={l.n_converters} hint="first ECG called normal" />
                  <Stat label="Stayed normal" value={l.n_stable} />
                  <Stat label="Median lead" value={`${l.median_lead_days.toFixed(0)} d`} hint={`${l.n_lead_beyond_180_days} beyond 6 months`} />
                  <Stat label="Verdict" value={l.verdict.replace(/_/g, " ")} hint="not a positive finding" />
                </div>

                <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
                  <Plain kind="auroc" value={l.model.auroc} pair={["converter", "stable"]} hint={`${l.model.name} — the platform`} />
                  <Plain kind="auroc" value={l.age_only.auroc} pair={["converter", "stable"]} hint="age alone — better than the platform" />
                  <Plain kind="auroc" value={l.age_plus_model.auroc} pair={["converter", "stable"]} hint="age and the platform together" />
                </div>

                <div className="mt-4 rounded-md bg-slate-900 p-4 text-sm leading-relaxed text-slate-100">
                  Fitted together, the platform&rsquo;s coefficient over age is{" "}
                  <span className="font-mono">
                    [{l.age_plus_model.model_coefficient_lo.toFixed(3)},{" "}
                    {l.age_plus_model.model_coefficient_hi.toFixed(3)}]
                  </span>
                  {l.age_plus_model.includes_zero ? " — which includes zero." : "."}{" "}
                  On this data we do not detect earlier than a clinician would. We
                  detect that the patient is older. We report it as a negative.
                </div>
                <p className="mt-3 text-xs leading-relaxed text-slate-500">
                  {l.model.scores}. No model was retrained for this analysis, so it is
                  leakage-correct by construction.
                </p>
              </Card>

              <Card title="How to say this out loud">
                <ul className="space-y-2 text-sm text-slate-700">
                  <li>
                    <strong>Say:</strong> &ldquo;Among patients with a recorded
                    infarction we separate recent from chronic at{" "}
                    {s.models.find((m) => m.name === "rbf_svm")?.mean_auroc_across_folds.toFixed(3)}
                    , and that is not age — the groups are{" "}
                    {s.age_control.median_age_early} and {s.age_control.median_age_late}.&rdquo;
                  </li>
                  <li>
                    <strong>Say:</strong> &ldquo;We tested whether we detect earlier
                    than a clinician. On our data that signal was age. We report it as
                    a null.&rdquo;
                  </li>
                  <li>
                    <strong>Never say:</strong> &ldquo;We detect heart attacks early in
                    the population.&rdquo; The cohort excludes{" "}
                    {(s.exclusions.no_staging_recorded + s.exclusions.staging_unknown).toLocaleString()}{" "}
                    records.
                  </li>
                </ul>
              </Card>
            </>
          );
        }}
      </Resolve>
    </>
  );
}
