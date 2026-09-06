"use client";
import { useEffect, useState } from "react";
import { fetchApi, type Loaded } from "./api";

/** Fetch a route, refetching whenever the params change (arm, fold, model). */
export function useApi<T>(
  path: string | null,
  params?: Record<string, string | number>
): Loaded<T> {
  const [result, setResult] = useState<Loaded<T>>({ state: "loading" });
  const key = `${path}|${JSON.stringify(params ?? {})}`;

  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    setResult({ state: "loading" });

    fetchApi<T>(path, params, controller.signal)
      .then((r) => {
        if (!controller.signal.aborted) setResult(r);
      })
      .catch(() => {
        // An abort is the normal path when params change mid-flight.
        if (!controller.signal.aborted) {
          setResult({ state: "error", message: "request failed" });
        }
      });

    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return result;
}
