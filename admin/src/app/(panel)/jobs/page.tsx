"use client";

import { AlertTriangle } from "lucide-react";

import { StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, SearchBox } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminJobRow } from "@/lib/api/types";
import { ago, date, label, rs } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const STATUSES = ["accepted", "materials_pending", "in_progress", "ready", "completed", "disputed", "settled", "cancelled"];

const columns: Column<AdminJobRow>[] = [
  {
    key: "title",
    header: "Job",
    primary: true,
    cell: (j) => (
      <span className="flex flex-col">
        <span>#{j.id} · {j.title}</span>
        <span className="text-xs font-normal text-muted">{j.customer.name} ↔ {j.craftsman.name}</span>
      </span>
    ),
  },
  { key: "total", header: "Agreed", cell: (j) => rs(j.agreed_total) },
  { key: "paid", header: "Paid", cell: (j) => <span className={j.paid_total >= j.agreed_total ? "text-success" : "text-muted"}>{rs(j.paid_total)}</span>, hideOnMobile: true },
  { key: "due", header: "Due date", cell: (j) => date(j.agreed_date), hideOnMobile: true },
  { key: "when", header: "Started", cell: (j) => ago(j.created_at), hideOnMobile: true },
  {
    key: "status",
    header: "Status",
    cell: (j) => (
      <span className="inline-flex items-center gap-1.5">
        <StatusBadge status={j.status} />
        {j.dispute_status === "open" ? <AlertTriangle className="size-4 text-danger" aria-label="Open dispute" /> : null}
      </span>
    ),
  },
];

export default function JobsPage() {
  const { values, offset, set } = useUrlState({ status: "", q: "", customer_id: "", craftsman_id: "" });
  const list = usePage<AdminJobRow>("/admin/jobs", { status: values.status || null, q: values.q || null, customer_id: values.customer_id || null, craftsman_id: values.craftsman_id || null }, offset);
  return (
    <>
      <PageHeader title="Jobs" description="Commission work agreed from an accepted quote. Read-only: the customer and craftsman record progress and payments." />
      <ListCard
        filters={
          <FilterBar>
            <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Title, customer or craftsman" />
            <div className="flex flex-1 justify-end">
              <FilterSelect label="Status" value={values.status} onChange={(v) => set({ status: v })} options={STATUSES.map((s) => ({ value: s, label: label(s) }))} />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable columns={columns} rows={list.data?.items} rowKey={(j) => j.id} rowHref={(j) => `/jobs/${j.id}`} loading={list.isFetching} error={list.error} onRetry={() => list.refetch()} empty={{ title: "No jobs match", message: "A job starts when a customer accepts a quote." }} />
      </ListCard>
    </>
  );
}
