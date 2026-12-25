"use client";

import { StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, SearchBox, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { Thumb } from "@/components/ui/media";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminProduct } from "@/lib/api/types";
import { ago, rs } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useTemplateCategories } from "@/lib/hooks/use-reference";
import { useUrlState } from "@/lib/hooks/use-url-state";

const STATUSES = [
  ["pending_review", "Pending review"],
  ["active", "Active"],
  ["rejected", "Rejected"],
  ["sold_out", "Sold out"],
  ["archived", "Removed"],
  ["draft", "Draft"],
] as const;

const cover = (r: AdminProduct) => {
  const imgs = r.product.images ?? [];
  return (imgs.find((i) => i.is_primary) ?? imgs[0])?.thumb_url;
};

const columns: Column<AdminProduct>[] = [
  {
    key: "title",
    header: "Product",
    primary: true,
    cell: (r) => (
      <span className="flex items-center gap-3">
        <Thumb src={cover(r)} alt={r.product.title} className="size-10" />
        <span className="flex min-w-0 flex-col">
          <span className="truncate">{r.product.title}</span>
          <span className="text-xs font-normal text-muted">{r.product.category.name}{r.product.reclaimed?.verified ? " · reclaimed ✓" : ""}</span>
        </span>
      </span>
    ),
  },
  { key: "craftsman", header: "Craftsman", cell: (r) => r.craftsman.display_name },
  { key: "price", header: "Price", cell: (r) => <span className="whitespace-nowrap">{rs(r.product.price)} × {r.product.quantity}</span> },
  { key: "when", header: "Submitted", cell: (r) => <span className="whitespace-nowrap">{ago(r.product.submitted_at ?? r.product.updated_at)}</span>, hideOnMobile: true },
  { key: "status", header: "Status", cell: (r) => <StatusBadge status={r.product.status} /> },
];

export default function ProductsPage() {
  const { values, offset, set } = useUrlState({ status: "pending_review", q: "", category_id: "", craftsman_id: "" });
  const categories = useTemplateCategories();
  const list = usePage<AdminProduct>(
    "/admin/products",
    { status: values.status, q: values.q || null, category_id: values.category_id || null, craftsman_id: values.craftsman_id || null },
    offset,
  );
  return (
    <>
      <PageHeader title="Products" description="Finished pieces craftsmen sell. Check the photos, price and any reclaimed-material claim before it goes live." />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.status} onChange={(v) => set({ status: v })} options={STATUSES.map(([value, l]) => ({ value, label: l }))} />
            <div className="flex flex-1 flex-col gap-2 sm:flex-row sm:justify-end">
              <FilterSelect label="Category" value={values.category_id} onChange={(v) => set({ category_id: v })} options={categories.list.map((c) => ({ value: String(c.id), label: c.name }))} />
              <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Title or craftsman" />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(r) => r.product.id}
          rowHref={(r) => `/products/${r.product.id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: values.status === "pending_review" ? "No products waiting" : "No products here", message: "New submissions show up here first." }}
        />
      </ListCard>
    </>
  );
}
