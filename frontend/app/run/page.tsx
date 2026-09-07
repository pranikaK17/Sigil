"use client";
import { useRef, useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead } from "@/components/Controls";
import { useArm } from "@/lib/arm";
import { apiUrl } from "@/lib/api";
import type { TrainEvent } from "@/lib/types";

/**
 * The one screen that makes the platform run something on demand. It streams a
 * REDUCED training run: fewer rows, fewer folds, a hard deadline, nothing
 * written to artifacts/. The cached figure is shown beside the live one the
 * whole time so a demo run can never be read as the reported result.
 */
export default function RunPage() {
  const { arm } = useArm();
  const [events, setEvents] = useState<TrainEvent[]>([]);
  const [running, setRunning] = useState(false);
  const sourceRef = useRef<EventSource | null>(null);

  function start() {
    sourceRef.current?.close();
    setEvents([]);
    setRunning(true);

    const source = new EventSource(apiUrl("/train", { arm }));
    sourceRef.current = source;

    source.onmessage = (message) => {
      const event: TrainEvent = JSON.parse(message.data);
      setEvents((prev) => [...prev, event]);
      if (["done", "timeout", "error"].includes(event.stage)) {
        source.close();
        setRunning(false);
      }
    };

    source.onerror = () => {
      source.close();
      setRunning(false);
    };
  }

  function stop() {
    sourceRef.current?.close();
    setRunning(false);
  }

  const final = events.find((e) => e.stage === "done");
  const timedOut = events.find((e) => e.stage === "timeout");
  const failed = events.find((e) => e.stage === "error");
  const cached = events.find((e) => e.cached_auroc !== undefined)?.cached_auroc ?? null;

  return (
    <>
      <PageHead
        title="Run Training"
        subtitle="Start a live run and watch the pipeline move. Reduced configuration, on purpose."
      />
      <LinkBadge n={3} />

      <Card title="What this does, and what it does not">
        <p className="text-sm leading-relaxed text-slate-700">
          This runs a genuine training pass — real folds, the real selected panel, a real
          SVM fit — on a fraction of the rows, with a hard deadline. It exists so you can
          see the pipeline execute rather than take a cached number on trust. It is{" "}
          <strong>not</strong> the reported result: it writes nothing to{" "}
          <span className="font-mono text-xs">artifacts/</span>, and the figure produced
          by the full sealed pipeline is shown beside it for comparison.
        </p>
        <div className="mt-4 flex items-center gap-3">
          <button
            onClick={running ? stop : start}
            className={`rounded-md px-4 py-2 text-sm font-medium transition ${
              running
                ? "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                : "bg-slate-900 text-white hover:bg-slate-700"
            }`}
          >
            {running ? "Stop" : "Start reduced run"}
          </button>
          {running && (
            <span className="flex items-center gap-2 text-xs text-slate-500">
              <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-500" />
              running
            </span>
          )}
        </div>
      </Card>

      {(final || timedOut) && (
        <Card title="Result" subtitle="Live run beside the pipeline's cached figure.">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <Stat
              label="Live (reduced)"
              value={
                final?.live_auroc != null ? final.live_auroc.toFixed(4) : "—"
              }
              hint="demo run, not reported"
            />
            <Stat
              label="Cached (full pipeline)"
              value={cached != null ? cached.toFixed(4) : "—"}
              hint="the reported figure"
            />
            <Stat
              label="Elapsed"
              value={final?.elapsed != null ? `${final.elapsed}s` : "—"}
            />
          </div>
          <p className="mt-4 rounded-md bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
            {final?.message ?? timedOut?.message}
          </p>
        </Card>
      )}

      {failed && (
        <Card title="Run failed">
          <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-900">
            {failed.message}
          </div>
        </Card>
      )}

      {events.length > 0 && (
        <Card title="Stream" subtitle="Each event as the backend emitted it.">
          <div className="space-y-2">
            {events.map((e, i) => (
              <EventRow key={i} event={e} />
            ))}
          </div>
        </Card>
      )}
    </>
  );
}

function EventRow({ event }: { event: TrainEvent }) {
  const tone =
    event.stage === "error"
      ? "border-red-200 bg-red-50"
      : event.stage === "done"
      ? "border-emerald-200 bg-emerald-50"
      : "border-slate-200 bg-white";

  return (
    <div className={`rounded-md border p-3 text-sm ${tone}`}>
      <div className="flex items-center justify-between">
        <span className="font-mono text-xs text-slate-600">{event.stage}</span>
        {event.elapsed != null && (
          <span className="text-xs tabular-nums text-slate-400">{event.elapsed}s</span>
        )}
      </div>

      {event.message && (
        <p className="mt-1 text-xs leading-relaxed text-slate-600">{event.message}</p>
      )}

      {event.stage === "fold_start" && (
        <p className="mt-1 text-xs text-slate-600">
          Fold {event.fold} · {event.n_train} training rows · {event.n_test} test rows
        </p>
      )}

      {event.stage === "fold_start" && event.markers && (
        <div className="mt-2 flex flex-wrap gap-1">
          {event.markers.map((m) => (
            <span key={m} className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">
              {m}
            </span>
          ))}
        </div>
      )}

      {event.stage === "fold_done" && (
        <p className="mt-1 text-xs text-slate-600">
          Fold {event.fold} AUROC{" "}
          <span className="font-medium tabular-nums">
            {event.auroc != null ? event.auroc.toFixed(4) : "—"}
          </span>
        </p>
      )}
    </div>
  );
}
