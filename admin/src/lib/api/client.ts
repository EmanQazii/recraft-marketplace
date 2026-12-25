/**
 * Browser-side API access. Calls go through the panel's own /api/proxy, which adds the
 * admin's token, so a path here is the backend path after /api/v1 (e.g. "/admin/listings").
 * Errors keep the backend's shape: {error: {code, message, details}}.
 */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly details: Record<string, unknown> | null = null,
  ) {
    super(message);
    this.name = "ApiError";
  }

  /** Pydantic field errors as {field: message}, for showing next to inputs. */
  get fieldErrors(): Record<string, string> {
    const errors = (this.details?.errors ?? this.details?.fields) as unknown;
    const out: Record<string, string> = {};
    if (Array.isArray(errors)) {
      for (const e of errors as { loc?: unknown[]; field?: string; msg?: string; message?: string }[]) {
        const field = e.field ?? (Array.isArray(e.loc) ? String(e.loc[e.loc.length - 1]) : undefined);
        if (field) out[field] = (e.msg ?? e.message ?? "Invalid value").replace(/^Value error, /, "");
      }
    }
    return out;
  }
}

export type Query = Record<string, string | number | boolean | null | undefined | (string | number)[]>;

export function toSearch(query?: Query): string {
  if (!query) return "";
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(query)) {
    if (v === undefined || v === null || v === "") continue;
    if (Array.isArray(v)) v.forEach((x) => params.append(k, String(x)));
    else params.set(k, String(v));
  }
  const s = params.toString();
  return s ? `?${s}` : "";
}

export async function parseError(res: Response): Promise<ApiError> {
  const data = await res.json().catch(() => null);
  const err = data?.error;
  if (err?.code) return new ApiError(res.status, err.code, err.message ?? "Something went wrong.", err.details ?? null);
  if (Array.isArray(data?.detail)) {
    return new ApiError(res.status, "VALIDATION_ERROR", "Check the highlighted fields.", { errors: data.detail });
  }
  return new ApiError(res.status, "UNKNOWN_ERROR", "Something went wrong. Please try again.");
}

let onUnauthenticated: (() => void) | null = null;
/** The app shell registers a redirect to /login for an ended session. */
export function setUnauthenticatedHandler(fn: () => void) {
  onUnauthenticated = fn;
}

export async function api<T>(
  path: string,
  init: { method?: string; query?: Query; body?: unknown } = {},
): Promise<T> {
  const res = await fetch(`/api/proxy${path}${toSearch(init.query)}`, {
    method: init.method ?? "GET",
    headers: init.body !== undefined ? { "content-type": "application/json" } : undefined,
    body: init.body !== undefined ? JSON.stringify(init.body) : undefined,
    cache: "no-store",
  });
  if (res.status === 401) {
    onUnauthenticated?.();
  }
  if (!res.ok) throw await parseError(res);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}
