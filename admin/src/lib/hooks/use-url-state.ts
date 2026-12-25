"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useMemo } from "react";

/**
 * List filters live in the URL (?status=pending&q=ply&offset=20), so a filtered queue can be
 * linked, reloaded and reached with the back button. Changing a filter resets the page.
 */
export function useUrlState<K extends string>(defaults: Record<K, string>) {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();

  const values = useMemo(() => {
    const out = {} as Record<K, string>;
    for (const k of Object.keys(defaults) as K[]) out[k] = params.get(k) ?? defaults[k];
    return out;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params]);

  const offset = Number(params.get("offset") ?? 0) || 0;

  const set = useCallback(
    (patch: Partial<Record<K | "offset", string | number>>) => {
      const next = new URLSearchParams(params.toString());
      if (!("offset" in patch)) next.delete("offset");
      for (const [k, v] of Object.entries(patch)) {
        const d = (defaults as Record<string, string>)[k];
        if (v === "" || v === undefined || String(v) === d || (k === "offset" && Number(v) === 0)) next.delete(k);
        else next.set(k, String(v));
      }
      const s = next.toString();
      router.replace(s ? `${pathname}?${s}` : pathname, { scroll: false });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [params, pathname, router],
  );

  return { values, offset, set };
}
