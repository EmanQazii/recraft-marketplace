"use client";

import { StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, SearchBox, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import type { Transport } from "@/lib/api/types";
import { ago, km, label, num, rs } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const STATUSES = [
  ["pending", "Needs a fee or booking"],
  ["arranged", "Arranged"],
  ["in_transit", "In transit"],
  ["delivered", "Delivered"],
  ["cancelled", "Cancelled"],
  ["", "All"],
] as const;

const columns: Column<Transport>[] = [
  {
    key: "order",
    header: "Order",
    primary: true,
    cell: (t) => (
      <span className="flex flex-col">
        <span>Order #{t.order_id} · {label(t.order_type)}</span>
        <span className="text-xs font-normal text-muted">{t.provider.name} → {t.buyer.name}</span>
      </span>
    ),
  },
  { key: "dropoff", header: "Drop-off", cell: (t) => <span className="line-clamp-2 max-w-xs text-muted">{t.dropoff_address ?? "—"}</span>, hideOnMobile: true },
  { key: "load", header: "Load", cell: (t) => `${km(t.distance_km)} · ${t.weight_kg != null ? `${num(t.weight_kg, 0)} kg` : "—"}`, hideOnMobile: true },
  {
    key: "fee",
    header: "Fee",
    cell: (t) => (
      <span className="flex flex-col">
        <span>{rs(t.final_fee ?? t.delivery_fee)}</span>
        <span className="text-xs text-muted">{t.final_fee != null ? "final" : `estimate ${rs(t.suggested_fee)}`}</span>
      </span>
    ),
  },
  { key: "order_status", header: "Order", cell: (t) => <StatusBadge status={t.order_status} /> },
  { key: "when", header: "Placed", cell: (t) => ago(t.created_at), hideOnMobile: true },
  { key: "status", header: "Transport", cell: (t) => <StatusBadge status={t.status} /> },
];

export default function TransportPage() {
  const { values, offset, set } = useUrlState({ status: "pending", q: "" });
  const list = usePage<Transport>("/admin/transport", { status: values.status || null, q: values.q || null }, offset);
  return (
    <>
      <PageHeader title="Transport" description="Orders where the buyer chose ReCraft-arranged delivery. Set the final fee while the order is placed, then book a transporter once the buyer has confirmed." />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.status} onChange={(v) => set({ status: v })} options={STATUSES.map(([value, l]) => ({ value, label: l }))} />
            <div className="flex flex-1 justify-end">
              <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Buyer, transporter or address" />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(t) => t.order_id}
          rowHref={(t) => `/transport/${t.order_id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: "Nothing here", message: "Platform-arranged orders show up here when they are placed." }}
        />
      </ListCard>
    </>
  );
}
