"use client";

import { StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, SearchBox, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { Thumb } from "@/components/ui/media";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminPortfolio } from "@/lib/api/types";
import { ago } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const STATUSES = [
  ["pending", "Pending"],
  ["approved", "Approved"],
  ["rejected", "Rejected"],
] as const;

const cover = (r: AdminPortfolio) => {
  const imgs = r.item.images ?? [];
  return (imgs.find((i) => i.is_primary) ?? imgs[0])?.thumb_url;
};

const columns: Column<AdminPortfolio>[] = [
  {
    key: "title",
    header: "Work",
    primary: true,
    cell: (r) => (
      <span className="flex items-center gap-3">
        <Thumb src={cover(r)} alt={r.item.title} className="size-10" />
        <span className="truncate">{r.item.title}</span>
      </span>
    ),
  },
  { key: "craftsman", header: "Craftsman", cell: (r) => r.craftsman.display_name },
  { key: "category", header: "Category", cell: (r) => r.item.category?.name ?? "—", hideOnMobile: true },
  { key: "photos", header: "Photos", cell: (r) => r.item.images?.length ?? 0, hideOnMobile: true },
  { key: "when", header: "Added", cell: (r) => ago(r.item.created_at), hideOnMobile: true },
  { key: "status", header: "Status", cell: (r) => <StatusBadge status={r.item.status} /> },
];

export default function PortfolioPage() {
  const { values, offset, set } = useUrlState({ status: "pending", q: "", craftsman_id: "" });
  const list = usePage<AdminPortfolio>(
    "/admin/portfolio",
    { status: values.status || null, q: values.q || null, craftsman_id: values.craftsman_id || null },
    offset,
  );
  return (
    <>
      <PageHeader title="Portfolio" description="Past work craftsmen show on their profile. Approve photos that are their own, clear and appropriate." />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.status} onChange={(v) => set({ status: v })} options={STATUSES.map(([value, l]) => ({ value, label: l }))} />
            <div className="flex flex-1 justify-end">
              <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Title or craftsman" />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(r) => r.item.id}
          rowHref={(r) => `/portfolio/${r.item.id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: values.status === "pending" ? "No portfolio items waiting" : "No items here", message: "New uploads show up under Pending." }}
        />
      </ListCard>
    </>
  );
}
