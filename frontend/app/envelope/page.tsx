"use client";
import { useState } from "react";
import Card from "@/components/Card";
import Stat from "@/components/Stat";
import LinkBadge from "@/components/LinkBadge";
import { PageHead } from "@/components/Controls";
import { Resolve } from "@/components/State";
import { useApi } from "@/lib/useApi";
import type { Seal } from "@/lib/types";

export default function EnvelopePage() {
  const seal = useApi<Seal>("/seal");
  const protocol = useApi<{ filename: string; text: string }>("/protocol");
  const [open, setOpen] = useState(false);

  return (
    <>
      <PageHead
        title="Sealed Envelope"
        subtitle="The evaluation rules were fixed and hashed before any model was scored."
      />
      <LinkBadge n={5} />

      <Card title="Why this exists">
        <p className="text-sm leading-relaxed text-slate-700">
          A result is only meaningful if the test that produced it was chosen in advance.
          The protocol below — folds, metrics, the primary comparison, the decision rule —
          was written first and hashed. Because the hash is in git history, the seal can be
          shown to predate the results. Anything measured afterwards is reported against
          these rules, including where we failed to follow them.
        </p>
      </Card>

      <Card title="Seal">
        <Resolve call={seal}>
          {(s) => (
            <>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                <Stat label="Sealed on" value={s.sealed_on} />
                <Stat label="Files sealed" value={s.files.length} />
                <Stat
                  label="Published"
                  value={s.published ? "Yes" : "No"}
                  hint={s.published ? "public timestamp" : "local only"}
                />
              </div>
              <code className="mt-4 block break-all rounded bg-slate-900 px-3 py-2 font-mono text-[11px] text-slate-100">
                {s.hash}
              </code>
              <p className="mt-2 text-xs text-slate-500">{s.algorithm}</p>
              <ul className="mt-3 space-y-1">
                {s.files.map((f) => (
                  <li key={f} className="font-mono text-xs text-slate-600">
                    {f}
                  </li>
                ))}
              </ul>
              {!s.published && (
                <p className="mt-4 rounded-md bg-amber-50 p-3 text-xs text-amber-900">
                  This hash has not been posted anywhere public. It proves the protocol has
                  not changed since it was sealed, but not that it existed before the
                  results. Stating that plainly is part of the claim.
                </p>
              )}
            </>
          )}
        </Resolve>
      </Card>

      <Card title="The protocol itself" subtitle="Exactly the bytes that were hashed.">
        <Resolve call={protocol}>
          {(p) => (
            <>
              <button
                onClick={() => setOpen((v) => !v)}
                className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs transition hover:bg-slate-50"
              >
                {open ? "Hide" : "Show"} {p.filename}
              </button>
              {open && (
                <pre className="mt-3 max-h-96 overflow-auto rounded-md bg-slate-900 p-4 font-mono text-[11px] leading-relaxed text-slate-100">
                  {p.text}
                </pre>
              )}
            </>
          )}
        </Resolve>
      </Card>
    </>
  );
}
