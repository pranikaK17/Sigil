"use client";
import { useEffect, useState } from "react";
import { fetchApi, type Loaded } from "./api";

/**
 * Fetch a route, refetching whenever the params change (arm, fold, model).
 *
 * `nonce` refetches the same URL on demand: bump it after an action that
 * changes server state, such as restarting the inference worker. Anything that
 * belongs in the URL belongs in `params` instead.
 */
export function useApi<T>(
  path: string | null,
  params?: Record<string, string | number>,
  nonce?: number
): Loaded<T> {
  const [result, setResult] = useState<Loaded<T>>({ state: "loading" });
  const key = `${path}|${JSON.stringify(params ?? {})}|${nonce ?? 0}`;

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
