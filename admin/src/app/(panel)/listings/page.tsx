"use client";

import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, SearchBox, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { Thumb } from "@/components/ui/media";
import { PageHeader } from "@/components/ui/page-header";
import { StatusBadge } from "@/components/ui/badge";
import type { AdminListing } from "@/lib/api/types";
import { ago, mm, rs } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useMaterialTypes } from "@/lib/hooks/use-reference";
import { useUrlState } from "@/lib/hooks/use-url-state";

const STATUSES = [
  ["pending_review", "Pending review"],
  ["active", "Active"],
  ["rejected", "Rejected"],
  ["sold_out", "Sold out"],
  ["archived", "Removed"],
  ["draft", "Draft"],
] as const;

function cover(r: AdminListing) {
  const imgs = r.listing.images ?? [];
  return (imgs.find((i) => i.is_primary) ?? imgs[0])?.thumb_url;
}

const columns: Column<AdminListing>[] = [
  {
    key: "title",
    header: "Listing",
    primary: true,
    cell: (r) => (
      <span className="flex items-center gap-3">
        <Thumb src={cover(r)} alt={r.listing.title} className="size-10" />
        <span className="flex min-w-0 flex-col">
          <span className="truncate">{r.listing.title}</span>
          <span className="text-xs font-normal text-muted">{r.listing.material_type.name} · {mm(r.listing.length_mm, r.listing.width_mm, r.listing.thickness_mm)}</span>
        </span>
      </span>
    ),
  },
  { key: "seller", header: "Seller", cell: (r) => r.seller.business_name },
  { key: "price", header: "Price", cell: (r) => <span className="whitespace-nowrap">{rs(r.listing.price)} × {r.listing.quantity}</span> },
  { key: "grade", header: "Grade", cell: (r) => r.listing.grade.replace(/_/g, " "), hideOnMobile: true },
  { key: "when", header: "Submitted", cell: (r) => <span className="whitespace-nowrap">{ago(r.listing.submitted_at ?? r.listing.updated_at)}</span>, hideOnMobile: true },
  { key: "status", header: "Status", cell: (r) => <StatusBadge status={r.listing.status} /> },
];

export default function ListingsPage() {
  const { values, offset, set } = useUrlState({ status: "pending_review", q: "", material_type_id: "", seller_id: "" });
  const types = useMaterialTypes();
  const list = usePage<AdminListing>(
    "/admin/listings",
    { status: values.status, q: values.q || null, material_type_id: values.material_type_id || null, seller_id: values.seller_id || null },
    offset,
  );
  return (
    <>
      <PageHeader title="Material listings" description="Leftover materials sellers want to sell. Check the photos, size and price before a listing goes live." />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.status} onChange={(v) => set({ status: v })} options={STATUSES.map(([value, l]) => ({ value, label: l }))} />
            <div className="flex flex-1 flex-col gap-2 sm:flex-row sm:justify-end">
              <FilterSelect label="Material" value={values.material_type_id} onChange={(v) => set({ material_type_id: v })} options={types.types.map((t) => ({ value: String(t.id), label: `${t.category} · ${t.name}` }))} />
              <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Title or seller" />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(r) => r.listing.id}
          rowHref={(r) => `/listings/${r.listing.id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: values.status === "pending_review" ? "Nothing waiting for review" : "No listings here", message: "New submissions show up here first." }}
        />
      </ListCard>
    </>
  );
}
