import { NextResponse, type NextRequest } from "next/server";

const REFRESH_COOKIE = "rc_admin_rt";

/** Pages need a session cookie; without one, go to /login and come back afterwards. */
export function middleware(req: NextRequest) {
  const signedIn = req.cookies.has(REFRESH_COOKIE);
  const { pathname, search } = req.nextUrl;
  if (pathname === "/login") {
    return signedIn ? NextResponse.redirect(new URL("/", req.url)) : NextResponse.next();
  }
  if (!signedIn) {
    const url = new URL("/login", req.url);
    if (pathname !== "/") url.searchParams.set("next", pathname + search);
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!api/|_next/|favicon.ico|.*\\.(?:png|svg|jpg|ico|webp)$).*)"],
};
