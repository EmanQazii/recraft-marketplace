import { afterEach, describe, expect, it, vi } from "vitest";

import { refreshTokens } from "./session";

const pair = { access_token: "a2", refresh_token: "r2", expires_in: 900 };

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("refreshTokens", () => {
  it("shares one backend refresh between requests that arrive together", async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify(pair), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const results = await Promise.all([refreshTokens("r1-shared"), refreshTokens("r1-shared"), refreshTokens("r1-shared")]);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(results).toEqual([pair, pair, pair]);
    // A late request with the same old token still gets the rotated pair, not a second refresh
    // (which the backend would treat as token reuse and revoke the session).
    expect(await refreshTokens("r1-shared")).toEqual(pair);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("refreshes again after the reuse window", async () => {
    vi.useFakeTimers();
    const fetchMock = vi.fn(async () => new Response(JSON.stringify(pair), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await refreshTokens("r1-window");
    vi.setSystemTime(Date.now() + 31_000);
    await refreshTokens("r1-window");
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("returns null when the backend refuses or is unreachable", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("{}", { status: 401 })));
    expect(await refreshTokens("r-revoked")).toBeNull();
    vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("fetch failed"); }));
    expect(await refreshTokens("r-down")).toBeNull();
  });
});
