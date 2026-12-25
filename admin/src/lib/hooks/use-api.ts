"use client";

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { useToast } from "@/components/ui/toast";
import { api, ApiError, type Query } from "@/lib/api/client";
import type { Page } from "@/lib/api/types";

export const PAGE_SIZE = 20;

/** A GET, cached under its path and query. */
export function useApi<T>(path: string | null, query?: Query, options?: { refetchInterval?: number }) {
  return useQuery<T, ApiError>({
    queryKey: [path, query ?? {}],
    queryFn: () => api<T>(path!, { query }),
    enabled: path !== null,
    placeholderData: keepPreviousData,
    refetchInterval: options?.refetchInterval,
  });
}

/** A paged list: limit and offset are added to the query. */
export function usePage<T>(path: string, query: Query, offset: number, limit = PAGE_SIZE) {
  return useApi<Page<T>>(path, { ...query, limit, offset });
}

/**
 * A write. On success it shows `success` as a toast and refetches everything under the
 * given path prefixes (e.g. ["/admin/listings", "/admin/overview"]), so lists, details and
 * sidebar counts stay in step.
 */
export function useAction<In, Out = unknown>(
  run: (input: In) => Promise<Out>,
  { success, invalidate }: { success?: string | ((out: Out) => string); invalidate: string[] },
) {
  const client = useQueryClient();
  const toast = useToast();
  return useMutation<Out, ApiError, In>({
    mutationFn: run,
    onSuccess: async (out) => {
      await client.invalidateQueries({
        predicate: (q) => typeof q.queryKey[0] === "string" && invalidate.some((p) => (q.queryKey[0] as string).startsWith(p)),
      });
      if (success) toast.show(typeof success === "function" ? success(out) : success);
    },
  });
}

/** Invalidated by every action, so the sidebar badges and dashboard follow. */
export const ALWAYS = ["/admin/overview", "/admin/logs"];

export { api };
