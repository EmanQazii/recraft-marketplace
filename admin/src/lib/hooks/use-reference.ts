"use client";

import type { components } from "@/lib/api/schema";
import { useApi } from "./use-api";

type MaterialCategory = components["schemas"]["MaterialCategoryOut"];
type TemplateCategory = components["schemas"]["TemplateCategoryOut"];

/** Material types (grouped by category) and template categories, for filters and names. */
export function useMaterialTypes() {
  const q = useApi<MaterialCategory[]>("/reference/material-types");
  const types = (q.data ?? []).flatMap((c) => c.types.map((t) => ({ ...t, category: c.name })));
  return { ...q, types, name: (id: number | null | undefined) => types.find((t) => t.id === id)?.name ?? (id ? `#${id}` : "—") };
}

export function useTemplateCategories() {
  const q = useApi<TemplateCategory[]>("/reference/template-categories");
  const list = q.data ?? [];
  return { ...q, list, name: (id: number) => list.find((c) => c.id === id)?.name ?? `#${id}` };
}
