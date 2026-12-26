import { cookies } from "next/headers";
import { NextResponse, type NextRequest } from "next/server";

import {
  ACCESS_COOKIE,
  API_BASE_URL,
  clearSession,
  errorBody,
  REFRESH_COOKIE,
  refreshTokens,
  setSession,
  type TokenPair,
} from "@/lib/server/session";

/**
 * Every browser call goes to /api/proxy/<path>, which forwards to API_BASE_URL/<path> with the
 * admin's bearer token. An expired access token is refreshed once and the call retried.
 */
async function forward(req: NextRequest, path: string[]): Promise<NextResponse> {
  const jar = await cookies();
  let access = jar.get(ACCESS_COOKIE)?.value;
  const refresh = jar.get(REFRESH_COOKIE)?.value;
  if (!refresh) return NextResponse.json(errorBody("NOT_AUTHENTICATED", "Please sign in."), { status: 401 });

  const target = `${API_BASE_URL}/${path.map(encodeURIComponent).join("/")}${req.nextUrl.search}`;
  const body = ["GET", "HEAD"].includes(req.method) ? undefined : await req.arrayBuffer();
  const contentType = req.headers.get("content-type");

  const send = (token: string | undefined) =>
    fetch(target, {
      method: req.method,
      headers: {
        ...(contentType ? { "content-type": contentType } : {}),
        ...(token ? { authorization: `Bearer ${token}` } : {}),
        accept: "application/json",
      },
      body,
      cache: "no-store",
    });

  let rotated: TokenPair | null = null;
  let upstream: Response;
  try {
    upstream = access ? await send(access) : new Response(null, { status: 401 });
    if (upstream.status === 401) {
      rotated = await refreshTokens(refresh);
      if (!rotated) {
        const res = NextResponse.json(errorBody("SESSION_EXPIRED", "Your session has ended. Please sign in again."), {
          status: 401,
        });
        clearSession(res);
        return res;
      }
      access = rotated.access_token;
      upstream = await send(access);
    }
  } catch {
    return NextResponse.json(errorBody("BACKEND_UNREACHABLE", "The ReCraft server is not answering."), { status: 502 });
  }

  const disposition = upstream.headers.get("content-disposition"); // downloads keep their file name
  const res = new NextResponse(upstream.status === 204 ? null : upstream.body, {
    status: upstream.status,
    headers: {
      "content-type": upstream.headers.get("content-type") ?? "application/json",
      ...(disposition ? { "content-disposition": disposition } : {}),
    },
  });
  if (rotated) setSession(res, rotated);
  return res;
}

type Ctx = { params: Promise<{ path: string[] }> };
const handler = async (req: NextRequest, ctx: Ctx) => forward(req, (await ctx.params).path);

export { handler as GET, handler as POST, handler as PUT, handler as PATCH, handler as DELETE };
