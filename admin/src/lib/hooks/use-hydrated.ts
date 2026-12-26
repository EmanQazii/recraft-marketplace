"use client";

import { useSyncExternalStore } from "react";

const subscribe = () => () => undefined;

/**
 * False on the server and during hydration, true from the first render after it. Content
 * that reads the query cache waits for this: the shell's queries (the sidebar counts, /me)
 * can answer before a page's code has loaded, and a page that hydrated with that data
 * would not match the server's HTML (React error #418).
 */
export function useHydrated(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
}
