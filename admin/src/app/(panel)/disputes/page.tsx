"use client";

import { Badge, StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import type { Dispute } from "@/lib/api/types";
import { ago, label, rs } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

function subjectLine(d: Dispute) {
  if (d.order) return { title: `Order #${d.order.id} · ${label(d.order.order_type)}`, sub: `${d.order.buyer_name} ↔ ${d.order.provider_name}`, amount: d.order.total };
  if (d.job) return { title: `Job #${d.job.id} · ${d.job.title}`, sub: `${d.job.customer_name} ↔ ${d.job.craftsman_name}`, amount: d.job.agreed_total };
  return { title: `Dispute #${d.id}`, sub: "", amount: null };
}

const columns: Column<Dispute>[] = [
  {
    key: "subject",
    header: "Case",
    primary: true,
    cell: (d) => {
      const s = subjectLine(d);
      return (
        <span className="flex flex-col">
          <span>{s.title}</span>
          <span className="text-xs font-normal text-muted">{s.sub}</span>
        </span>
      );
    },
  },
  { key: "raised", header: "Raised by", cell: (d) => <span>{d.raised_by.name} <Badge tone="muted">{d.raised_by.role}</Badge></span> },
  { key: "reason", header: "Reason", cell: (d) => <span className="line-clamp-2 max-w-xs text-muted">{d.reason}</span>, hideOnMobile: true },
  { key: "amount", header: "Value", cell: (d) => rs(subjectLine(d).amount), hideOnMobile: true },
  { key: "when", header: "Opened", cell: (d) => ago(d.created_at) },
  { key: "status", header: "Status", cell: (d) => (d.outcome ? <StatusBadge status={d.outcome} /> : <StatusBadge status={d.status} />) },
];

export default function DisputesPage() {
  const { values, offset, set } = useUrlState({ status: "open", subject: "" });
  const list = usePage<Dispute>("/admin/disputes", { status: values.status, subject: values.subject || null }, offset);
  return (
    <>
      <PageHeader title="Disputes" description="A buyer, customer, seller or craftsman says something went wrong. Read both sides and the record, then decide." />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.status} onChange={(v) => set({ status: v })} options={[{ value: "open", label: "Open" }, { value: "resolved", label: "Resolved" }]} />
            <div className="flex flex-1 justify-end">
              <FilterSelect label="About" value={values.subject} onChange={(v) => set({ subject: v })} options={[{ value: "order", label: "Orders" }, { value: "job", label: "Jobs" }]} />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(d) => d.id}
          rowHref={(d) => `/disputes/${d.id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: values.status === "open" ? "No open disputes" : "No resolved disputes yet", message: "Disputes can be opened within the dispute window after completion." }}
        />
      </ListCard>
    </>
  );
}
