"use client";
import { useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead } from "@/components/Controls";
import { Loading, NotReady, ErrorBox } from "@/components/State";
import { useApi } from "@/lib/useApi";
import { apiUrl } from "@/lib/api";
import type { LiveStatus, LiveRecords, LivePrediction } from "@/lib/types";

/**
 * The one screen that answers "I have a patient in front of me, what now?"
 *
 * Every other screen in this app reports a cohort statistic. This one takes a
 * single ECG recording, pushes it through the real pipeline -- 120 features,
 * the 12-marker QUBO panel, one statevector simulation, the quantum kernel,
 * calibration, the sealed risk tiers -- and returns a decision.
 *
 * It is additive. If artifacts/inference/ has not been exported, this screen
 * shows the command that would build it and the other ten screens are
 * untouched.
 *
 * THE SIGN. Arm C's positive class is NORM, the HEALTHY class, so the model's
 * raw output is P(normal). This screen leads with P(abnormal) and shows the
 * sealed scale beside it, labelled. See lib/orientation.ts.
 */
export default function ClinicPage() {
  const [statusNonce, setStatusNonce] = useState(0);
  const status = useApi<LiveStatus>("/live/status", undefined, statusNonce);
  const records = useApi<LiveRecords>("/live/records", { limit: 40 });
  const [ecgId, setEcgId] = useState<string>("");
  const [result, setResult] = useState<LivePrediction | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function score(id: string) {
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const r = await fetch(apiUrl("/live/predict", { ecg_id: id }), {
        method: "POST",
        cache: "no-store",
      });
      const data = await r.json();
      if (data.ready === false) {
        setError(data.refused ?? data.needs ?? "the request was refused");
      } else {
        setResult(data as LivePrediction);
        setEcgId(id);
        // A prediction starts the worker if it was down, so the badge above
        // would otherwise keep saying "cold" while the process is warm.
        setStatusNonce((n) => n + 1);
      }
    } catch {
      setError("Cannot reach the API. Start it with: uvicorn app.main:app --port 8000 --app-dir backend");
    } finally {
      setBusy(false);
    }
  }

  async function reset() {
    setBusy(true);
    try {
      await fetch(apiUrl("/live/reset"), { method: "POST", cache: "no-store" });
      setResult(null);
      setError(null);
      setStatusNonce((n) => n + 1);
    } catch {
      setError("Cannot reach the API to restart the worker.");
    } finally {
      setBusy(false);
    }
  }

  if (status.state === "loading") return <Loading label="Checking the inference bundle" />;
  if (status.state === "error") return <ErrorBox message={status.message} />;
  if (status.state === "not-ready")
    return (
      <>
        <PageHead title="Screening Clinic" subtitle="One recording, one decision." />
        <LinkBadge n={4} />
        <NotReady needs={status.needs} />
      </>
    );

  const s = status.data;
  const warm = s.worker?.warm ?? false;

  return (
    <>
      <PageHead
        title="Screening Clinic"
        subtitle="One ECG recording in, one decision out — scored by the real pipeline, not a lookup."
      />
      <LinkBadge n={4} />

      <Card title="What this screen does that the others do not">
        <p className="text-sm leading-relaxed text-slate-700">
          Every other screen reports a number about a cohort. This one takes a single
          recording, reads its raw waveform from disk, extracts the same 120 features the
          pipeline was trained on, reduces to the {s.n_folds}-fold QUBO marker panel, runs{" "}
          <strong>one statevector simulation</strong>, and returns a decision. The models
          are the exact objects that produced the published numbers —{" "}
          <code className="rounded bg-slate-100 px-1 text-[11px]">
            ml/tests/test_live_inference.py
          </code>{" "}
          replays held-out recordings from their raw bytes and requires the result to match
          the stored predictions.
        </p>
        <p className="mt-2 text-sm leading-relaxed text-slate-700">
          A recording is scored by <strong>the one fold that held it out</strong>. The other
          four folds trained on it, so any other answer would be reporting memorisation as
          prediction.
        </p>
      </Card>

      <Card
        title="Pick a held-out recording"
        subtitle="Real PTB-XL ECGs. Each was excluded from the model that scores it."
      >
        {records.state === "ready" ? (
          <>
            <div className="flex flex-wrap gap-1.5">
              {records.data.records.slice(0, 24).map((r) => (
                <button
                  key={r.ecg_id}
                  onClick={() => score(r.ecg_id)}
                  disabled={busy}
                  className={`rounded-md border px-2.5 py-1 font-mono text-xs transition disabled:opacity-40 ${
                    ecgId === r.ecg_id
                      ? "border-slate-900 bg-slate-900 text-white"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {r.ecg_id}
                  <span className="ml-1 text-[10px] opacity-60">f{r.held_out_fold}</span>
                </button>
              ))}
            </div>
            <p className="mt-2 text-xs text-slate-400">
              {records.data.note}
            </p>
          </>
        ) : (
          <Loading label="Loading held-out records" />
        )}
      </Card>

      <Card
        title="Inference worker"
        subtitle="Scoring one ECG costs milliseconds; starting Python and importing qiskit costs seconds."
      >
        <div className="flex flex-wrap items-center gap-3">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${
              warm ? "bg-emerald-50 text-emerald-800" : "bg-slate-100 text-slate-600"
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${warm ? "bg-emerald-500" : "bg-slate-400"}`}
            />
            {warm ? "warm" : "cold — the next click starts the process"}
          </span>
          {warm && (
            <span className="text-xs text-slate-500 tabular-nums">
              {s.worker.calls_served} served
              {s.worker.up_seconds !== null && ` · up ${s.worker.up_seconds.toFixed(0)}s`}
            </span>
          )}
          <button
            onClick={reset}
            disabled={busy}
            className="rounded-md border border-slate-200 bg-white px-2.5 py-1 text-xs text-slate-600 transition hover:bg-slate-100 disabled:opacity-40"
          >
            Restart worker
          </button>
        </div>
        <p className="mt-2 text-xs leading-relaxed text-slate-500">
          One long-lived <code className="rounded bg-slate-100 px-1">ml/src/infer_ptbxl.py</code>{" "}
          process holds the fitted models in memory. It is still a subprocess, so the
          backend imports nothing from <code className="rounded bg-slate-100 px-1">ml/src</code>.
          If it is unavailable a fresh interpreter answers instead — same script, same
          models, same number, and the reply says so.
        </p>
      </Card>

      {busy && <Loading label="Running the quantum kernel on this recording" />}
      {error && <ErrorBox message={error} />}

      {result && <Decision result={result} status={s} />}
    </>
  );
}

function Decision({ result, status }: { result: LivePrediction; status: LiveStatus }) {
  const abstained = result.decision === "abstain";
  const tierColour =
    result.clinical_tier === "high_concern"
      ? "text-red-700"
      : result.clinical_tier === "low_concern"
        ? "text-emerald-700"
        : "text-amber-700";

  return (
    <>
      <Card
        title="Decision"
        subtitle={`Model ${result.model} · ${result.routing.mode.replace(/_/g, " ")} · ${result.elapsed_ms?.toFixed(0)} ms${result.path ? ` · ${result.path} process` : ""}`}
      >
        {/* The fallback is labelled rather than hidden. A demo that silently
            got slower is a demo nobody can explain on stage. */}
        {result.path === "cold" && (
          <div className="mb-3 rounded-md bg-amber-50 p-3 text-[12px] leading-relaxed text-amber-900">
            <span className="font-medium">Served cold.</span>{" "}
            {result.path_note ??
              "The warm worker was unavailable, so a fresh interpreter answered this one."}
          </div>
        )}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat
            label="P(abnormal)"
            value={`${(result.p_abnormal * 100).toFixed(1)}%`}
            hint="the clinical number"
          />
          <Stat
            label="Clinical tier"
            value={result.clinical_tier.replace(/_/g, " ")}
            hint={`sealed tier “${result.sealed_tier}” on P(NORM)`}
          />
          <Stat
            label="Confidence"
            value={result.confidence.toFixed(3)}
            hint={
              result.abstain_threshold === null
                ? "no abstention threshold computed"
                : `abstain below ${result.abstain_threshold.toFixed(3)}`
            }
          />
          <Stat
            label="Decision"
            value={abstained ? "Abstain" : "Answer"}
            hint={abstained ? "declines to answer" : "within confidence"}
          />
        </div>

        <div
          className={`mt-4 rounded-md p-3 text-sm ${
            abstained
              ? "bg-slate-100 text-slate-800"
              : result.clinical_tier === "high_concern"
                ? "bg-red-50 text-red-900"
                : "bg-emerald-50 text-emerald-900"
          }`}
        >
          <div className="font-medium">{result.action}</div>
          <div className="mt-0.5 text-xs opacity-80">{result.action_note}</div>
        </div>

        <p className="mt-3 text-xs text-slate-500">
          The model outputs {result.p_norm.toFixed(4)} = P(NORM). On this arm the positive
          class is the <strong>healthy</strong> one, so the sealed tiers run the other way
          round and the clinical number is 1 − p. {result.routing.reason}
        </p>

        {result.flags.out_of_distribution && (
          <p className="mt-2 rounded-md bg-amber-50 p-2 text-xs text-amber-900">
            {result.flags.n_markers_clipped} marker(s) fell outside the training 1st–99th
            percentile and were clipped. The model cannot see how extreme this recording
            actually is.
          </p>
        )}
      </Card>

      <Card
        title="Against the classical models"
        subtitle="Same recording, same 12 markers, same moment."
      >
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <Stat
            label="Quantum kernel"
            value={`${(result.p_abnormal * 100).toFixed(1)}%`}
            hint={result.model}
          />
          {Object.entries(result.comparators).map(([name, c]) => (
            <Stat
              key={name}
              label={name}
              value={`${(c.p_abnormal * 100).toFixed(1)}%`}
              hint={name === status.best_model_on_this_arm ? "best on this arm" : "classical"}
            />
          ))}
        </div>
        {status.best_model_note && (
          <p className="mt-3 text-xs text-slate-500">{status.best_model_note}</p>
        )}
      </Card>

      {result.markers && (
        <Card
          title="What moved this prediction"
          subtitle="Leave-one-marker-out on this recording. Not SHAP."
        >
          <div className="space-y-2">
            {result.markers.slice(0, 8).map((m) => {
              const max = Math.max(
                ...result.markers!.map((r) => Math.abs(r.occlusion_delta_p_abnormal))
              );
              const w = max > 0 ? (Math.abs(m.occlusion_delta_p_abnormal) / max) * 100 : 0;
              return (
                <div key={m.marker} className="flex items-center gap-3">
                  <span className="w-28 shrink-0 font-mono text-[11px] text-slate-600">
                    {m.marker}
                  </span>
                  <div className="h-2 w-full rounded-full bg-slate-100">
                    <div
                      className={`h-2 rounded-full ${
                        m.occlusion_delta_p_abnormal >= 0 ? "bg-slate-800" : "bg-slate-400"
                      }`}
                      style={{ width: `${w}%` }}
                    />
                  </div>
                  <span className="w-20 shrink-0 text-right text-xs tabular-nums text-slate-500">
                    {m.occlusion_delta_p_abnormal >= 0 ? "+" : ""}
                    {m.occlusion_delta_p_abnormal.toFixed(4)}
                  </span>
                </div>
              );
            })}
          </div>
          <p className="mt-3 text-xs text-slate-500">
            Each bar is how much P(abnormal) moves when that marker is replaced by its
            training median and the record is re-scored through the quantum kernel. These
            are <strong>occlusion deltas, not SHAP values</strong> — they are not additive
            and do not sum to the prediction. The SHAP panel elsewhere in this app explains
            a different model (<code className="text-[11px]">random_forest</code>) at cohort
            level.
          </p>
        </Card>
      )}

      <Card title="What this is not">
        <p className="text-sm leading-relaxed text-slate-700">{result.disclaimer}</p>
        <p className="mt-2 text-sm leading-relaxed text-slate-700">
          The model is trained on <code className="text-[11px]">NORM vs rest</code>. It can
          say a recording looks abnormal; it cannot say <em>which</em> abnormality, and it
          does not name a diagnosis. PTB-XL recordings come from already-diagnosed patients,
          so nothing here demonstrates earlier detection than a clinician.
        </p>
      </Card>
    </>
  );
}
