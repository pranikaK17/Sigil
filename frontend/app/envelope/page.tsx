
"use client";
import { useState } from "react";
import Card from "@/components/Card";
import { mockSeal } from "@/lib/mock";

export default function EnvelopePage() {
  const [open, setOpen] = useState(false);

  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold">The Sealed Envelope</h1>
      <p className="mb-6 text-sm text-slate-600">
        We published a fingerprint of our evaluation plan before running any experiment.
      </p>

      <Card title="Published fingerprint" subtitle={`Sealed on ${mockSeal.sealed_on}`}>
        <code className="block break-all rounded bg-slate-900 p-4 font-mono text-xs text-emerald-300">
          {mockSeal.hash}
        </code>
        <button
          onClick={() => setOpen(!open)}
          className="mt-4 rounded-md bg-slate-900 px-4 py-2 text-sm text-white hover:bg-slate-700"
        >
          {open ? "Sealed contents shown below" : "Unseal"}
        </button>
      </Card>

      {open && (
        <Card title="What we committed to, in advance">
          <p className="text-sm text-slate-600">Protocol details would appear here once the backend is connected.</p>
        </Card>
      )}
    </>
  );
}