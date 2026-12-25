import { NextResponse } from "next/server";

import { API_BASE_URL, errorBody, setSession, type TokenPair } from "@/lib/server/session";

/** Signs in with the shared ReCraft account, but only admins get a panel session. */
export async function POST(req: Request) {
  const body = await req.json().catch(() => null);
  let upstream: Response;
  try {
    upstream = await fetch(`${API_BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ email: body?.email ?? "", password: body?.password ?? "" }),
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(errorBody("BACKEND_UNREACHABLE", "The ReCraft server is not answering."), { status: 502 });
  }
  const data = await upstream.json().catch(() => null);
  if (!upstream.ok) return NextResponse.json(data ?? errorBody("UNKNOWN_ERROR", "Sign-in failed."), { status: upstream.status });

  const { user, tokens } = data as { user: { is_admin: boolean }; tokens: TokenPair };
  if (!user?.is_admin) {
    // Do not leave a usable session behind for a non-admin.
    await fetch(`${API_BASE_URL}/auth/logout`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ refresh_token: tokens.refresh_token }),
    }).catch(() => undefined);
    return NextResponse.json(errorBody("NOT_AN_ADMIN", "This account is not an admin."), { status: 403 });
  }
  const res = NextResponse.json({ user });
  setSession(res, tokens);
  return res;
}
