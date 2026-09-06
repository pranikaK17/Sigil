import type { Loaded } from "@/lib/api";

export function Loading({ label = "Loading" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 py-6 text-sm text-slate-400">
      <span className="h-2 w-2 animate-pulse rounded-full bg-slate-400" />
      {label}…
    </div>
  );
}

/**
 * A stage that has not been run. This is deliberately not styled as an error:
 * an unrun stage is a fact about the pipeline, and the command that would fill
 * it in is the most useful thing to show.
 */
export function NotReady({ needs }: { needs: string }) {
  return (
    <div className="rounded-md border border-dashed border-slate-300 bg-slate-50 p-4">
      <div className="text-sm font-medium text-slate-700">Not computed yet</div>
      <p className="mt-1 text-xs text-slate-500">
        Nothing is shown here because nothing has been measured. To produce it:
      </p>
      <code className="mt-2 block rounded bg-slate-900 px-2 py-1.5 font-mono text-[11px] text-slate-100">
        {needs}
      </code>
    </div>
  );
}

export function ErrorBox({ message }: { message: string }) {
  return (
    <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-900">
      {message}
    </div>
  );
}

/** Render `children` only once real data has arrived. */
export function Resolve<T>({
  call,
  children,
}: {
  call: Loaded<T>;
  children: (data: T) => React.ReactNode;
}) {
  if (call.state === "loading") return <Loading />;
  if (call.state === "error") return <ErrorBox message={call.message} />;
  if (call.state === "not-ready") return <NotReady needs={call.needs} />;
  return <>{children(call.data)}</>;
}
