const BASE = process.env.NEXT_PUBLIC_API ?? "http://localhost:8000";

/**
 * Every backend route answers in one of three ways, and the UI has to tell
 * them apart. A stage that has not been run returns {ready:false, needs:...},
 * which is NOT an error -- it is the honest empty state that CLAUDE.md rule 5
 * exists to protect. Showing a plausible number there would be the one thing
 * this project cannot do.
 */
export type Loaded<T> =
  | { state: "loading" }
  | { state: "error"; message: string }
  | { state: "not-ready"; needs: string }
  | { state: "ready"; data: T };

export function apiUrl(path: string, params?: Record<string, string | number>) {
  const url = new URL(`${BASE}/api${path}`);
  for (const [k, v] of Object.entries(params ?? {})) {
    url.searchParams.set(k, String(v));
  }
  return url.toString();
}

export async function fetchApi<T>(
  path: string,
  params?: Record<string, string | number>,
  signal?: AbortSignal
): Promise<Loaded<T>> {
  let response: Response;
  try {
    response = await fetch(apiUrl(path, params), { cache: "no-store", signal });
  } catch {
    return {
      state: "error",
      message: `Cannot reach the API at ${BASE}. Start it with: uvicorn app.main:app --port 8000 --app-dir backend`,
    };
  }

  if (!response.ok) {
    return { state: "error", message: `${response.status} from ${path}` };
  }

  const body = await response.json();
  if (body?.ready === false) {
    return { state: "not-ready", needs: body.needs ?? body.error ?? "this stage has not been run" };
  }
  return { state: "ready", data: body as T };
}

export async function postFile<T>(path: string, file: File): Promise<Loaded<T>> {
  const form = new FormData();
  form.append("file", file);

  let response: Response;
  try {
    response = await fetch(apiUrl(path), { method: "POST", body: form });
  } catch {
    return { state: "error", message: `Cannot reach the API at ${BASE}.` };
  }

  if (!response.ok) return { state: "error", message: `${response.status} from ${path}` };

  const body = await response.json();
  if (body?.ready === false) {
    return { state: "error", message: body.error ?? body.needs ?? "upload rejected" };
  }
  return { state: "ready", data: body as T };
}
