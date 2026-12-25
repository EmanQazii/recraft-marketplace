"use client";

import { AlertTriangle } from "lucide-react";

import { Badge, StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, SearchBox } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminOrderRow } from "@/lib/api/types";
import { ago, label, rs } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const STATUSES = ["placed", "fee_revised", "confirmed", "ready", "out_for_delivery", "completed", "disputed", "settled", "rejected", "cancelled", "expired"];

const columns: Column<AdminOrderRow>[] = [
  {
    key: "order",
    header: "Order",
    primary: true,
    cell: (o) => (
      <span className="flex flex-col">
        <span>
          #{o.id} · {o.title}
          {o.item_count > 1 ? <span className="text-muted"> +{o.item_count - 1}</span> : null}
        </span>
        <span className="text-xs font-normal text-muted">{label(o.order_type)}{o.job_id ? ` · for job #${o.job_id}` : ""}</span>
      </span>
    ),
  },
  { key: "buyer", header: "Buyer", cell: (o) => o.buyer.name },
  { key: "provider", header: "Provider", cell: (o) => <span>{o.provider.name} <Badge tone="muted">{o.provider.kind}</Badge></span>, hideOnMobile: true },
  { key: "delivery", header: "Delivery", cell: (o) => label(o.delivery_method), hideOnMobile: true },
  { key: "total", header: "Total", cell: (o) => rs(o.total) },
  { key: "when", header: "Placed", cell: (o) => ago(o.created_at), hideOnMobile: true },
  {
    key: "status",
    header: "Status",
    cell: (o) => (
      <span className="inline-flex items-center gap-1.5">
        <StatusBadge status={o.status} />
        {o.dispute_status === "open" ? <AlertTriangle className="size-4 text-danger" aria-label="Open dispute" /> : null}
      </span>
    ),
  },
];

export default function OrdersPage() {
  const { values, offset, set } = useUrlState({ status: "", order_type: "", delivery_method: "", q: "", buyer_id: "", seller_id: "", craftsman_id: "", job_id: "" });
  const list = usePage<AdminOrderRow>(
    "/admin/orders",
    {
      status: values.status || null,
      order_type: values.order_type || null,
      delivery_method: values.delivery_method || null,
      q: values.q || null,
      buyer_id: values.buyer_id || null,
      seller_id: values.seller_id || null,
      craftsman_id: values.craftsman_id || null,
      job_id: values.job_id || null,
    },
    offset,
  );
  return (
    <>
      <PageHeader title="Orders" description="Every material and product order. Read-only: the buyer and provider move orders; you step in through disputes and transport." />
      <ListCard
        filters={
          <FilterBar>
            <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Buyer, provider or item" />
            <div className="flex flex-1 flex-col gap-2 sm:flex-row sm:flex-wrap sm:justify-end">
              <FilterSelect label="Status" value={values.status} onChange={(v) => set({ status: v })} options={STATUSES.map((s) => ({ value: s, label: label(s) }))} />
              <FilterSelect label="Type" value={values.order_type} onChange={(v) => set({ order_type: v })} options={[{ value: "material", label: "Material" }, { value: "product", label: "Product" }]} />
              <FilterSelect label="Delivery" value={values.delivery_method} onChange={(v) => set({ delivery_method: v })} options={["pickup", "seller_delivery", "platform_arranged"].map((d) => ({ value: d, label: label(d) }))} />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable columns={columns} rows={list.data?.items} rowKey={(o) => o.id} rowHref={(o) => `/orders/${o.id}`} loading={list.isFetching} error={list.error} onRetry={() => list.refetch()} empty={{ title: "No orders match", message: "Orders appear when buyers check out." }} />
      </ListCard>
    </>
  );
}
