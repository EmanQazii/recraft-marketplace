"use client";

import { Badge, StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, SearchBox, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { Thumb } from "@/components/ui/media";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminTemplate } from "@/lib/api/types";
import { ago, label } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useTemplateCategories } from "@/lib/hooks/use-reference";
import { useUrlState } from "@/lib/hooks/use-url-state";

const STATUSES = [
  ["", "All"],
  ["published", "Published"],
  ["draft", "Draft"],
  ["archived", "Archived"],
] as const;

const columns: Column<AdminTemplate>[] = [
  {
    key: "title",
    header: "Template",
    primary: true,
    cell: (t) => (
      <span className="flex items-center gap-3">
        <Thumb src={t.cover_image_url} alt={t.title} className="size-10" />
        <span className="flex min-w-0 flex-col">
          <span className="truncate">{t.title}</span>
          <span className="font-mono text-xs font-normal text-muted">{t.slug}</span>
        </span>
      </span>
    ),
  },
  { key: "category", header: "Category", cell: (t) => t.category.name },
  { key: "difficulty", header: "Difficulty", cell: (t) => <Badge tone={t.difficulty === "hard" ? "negative" : t.difficulty === "medium" ? "waiting" : "positive"}>{label(t.difficulty)}</Badge> },
  { key: "parts", header: "Parts", cell: (t) => t.part_count, hideOnMobile: true },
  { key: "hours", header: "Est. hours", cell: (t) => (t.est_hours != null ? t.est_hours : "—"), hideOnMobile: true },
  { key: "updated", header: "Updated", cell: (t) => ago(t.updated_at), hideOnMobile: true },
  { key: "status", header: "Status", cell: (t) => <StatusBadge status={t.status} /> },
];

export default function TemplatesPage() {
  const { values, offset, set } = useUrlState({ status: "", q: "", category: "" });
  const categories = useTemplateCategories();
  const list = usePage<AdminTemplate>("/admin/templates", { status: values.status || null, q: values.q || null, category: values.category || null }, offset);
  return (
    <>
      <PageHeader
        title="Project templates"
        description="Upcycling projects buyers can plan from leftover materials. Templates are loaded from the seed files; publish them when they are checked."
      />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.status} onChange={(v) => set({ status: v })} options={STATUSES.map(([value, l]) => ({ value, label: l }))} />
            <div className="flex flex-1 flex-col gap-2 sm:flex-row sm:justify-end">
              <FilterSelect label="Category" value={values.category} onChange={(v) => set({ category: v })} options={categories.list.map((c) => ({ value: c.slug, label: c.name }))} />
              <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Title or slug" />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(t) => t.id}
          rowHref={(t) => `/templates/${t.id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: "No templates here", message: "Run the template seed on the backend to load them." }}
        />
      </ListCard>
    </>
  );
}
