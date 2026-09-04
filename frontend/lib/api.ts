
const BASE = process.env.NEXT_PUBLIC_API ?? "http://localhost:8000";

// Flip to false once the backend serves real data.
export const USE_MOCK = true;

export async function get<T>(path: string, fallback: T): Promise<T> {
  if (USE_MOCK) return fallback;
  try {
    const r = await fetch(`${BASE}/api${path}`, { cache: "no-store" });
    if (!r.ok) return fallback;
    const j = await r.json();
    return j?.ready === false ? fallback : (j as T);
  } catch {
    return fallback;
  }
}