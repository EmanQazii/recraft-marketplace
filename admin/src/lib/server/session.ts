import "server-only";

import type { NextResponse } from "next/server";

/**
 * The admin session lives in two httpOnly cookies, so page scripts never see a token.
 * Only this server talks to the FastAPI backend (API_BASE_URL).
 */
export const ACCESS_COOKIE = "rc_admin_at";
export const REFRESH_COOKIE = "rc_admin_rt";

export const API_BASE_URL = (process.env.API_BASE_URL ?? "http://127.0.0.1:8000/api/v1").replace(/\/$/, "");
const SECURE = process.env.COOKIE_SECURE === "true";
const REFRESH_MAX_AGE = 30 * 24 * 3600; // backend refresh_token_days

export type TokenPair = { access_token: string; refresh_token: string; expires_in: number };

export function setSession(res: NextResponse, tokens: TokenPair): void {
  const base = { httpOnly: true, sameSite: "lax" as const, secure: SECURE, path: "/" };
  res.cookies.set(ACCESS_COOKIE, tokens.access_token, { ...base, maxAge: Math.max(60, tokens.expires_in) });
  res.cookies.set(REFRESH_COOKIE, tokens.refresh_token, { ...base, maxAge: REFRESH_MAX_AGE });
}

export function clearSession(res: NextResponse): void {
  res.cookies.delete(ACCESS_COOKIE);
  res.cookies.delete(REFRESH_COOKIE);
}

/**
 * The backend rotates refresh tokens and revokes the whole session if a rotated token is
 * presented again. Several requests can find the access token expired at once, so they share
 * one refresh per refresh token, and the result is kept briefly for requests still in flight.
 */
const inflight = new Map<string, { at: number; result: Promise<TokenPair | null> }>();
const REUSE_MS = 30_000;

export function refreshTokens(refreshToken: string): Promise<TokenPair | null> {
  const now = Date.now();
  for (const [k, v] of inflight) if (now - v.at > REUSE_MS) inflight.delete(k);
  const existing = inflight.get(refreshToken);
  if (existing) return existing.result;
  const result = fetch(`${API_BASE_URL}/auth/refresh`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
    cache: "no-store",
  })
    .then(async (r) => (r.ok ? ((await r.json()) as TokenPair) : null))
    .catch(() => null);
  inflight.set(refreshToken, { at: now, result });
  return result;
}

/** A local error in the backend's shape, so the client handles every failure one way. */
export function errorBody(code: string, message: string, details: Record<string, unknown> | null = null) {
  return { error: { code, message, details } };
}
