"use client";

import { Badge, StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminReport } from "@/lib/api/types";
import { ago, label } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const TARGETS = ["listing", "product", "craftsman", "job", "user", "review"];

const columns: Column<AdminReport>[] = [
  {
    key: "target",
    header: "Reported",
    primary: true,
    cell: (r) => (
      <span className="flex flex-col">
        <span>{r.target_label ?? <em className="text-muted">No longer exists</em>}</span>
        <span className="text-xs font-normal text-muted">{label(r.target_type)} #{r.target_id}{r.target_owner ? ` · ${r.target_owner.name}` : ""}</span>
      </span>
    ),
  },
  { key: "reason", header: "Reason", cell: (r) => <Badge tone={["scam", "unsafe", "harassment"].includes(r.reason) ? "negative" : "waiting"}>{label(r.reason)}</Badge> },
  { key: "reporter", header: "Reporter", cell: (r) => r.reporter.name, hideOnMobile: true },
  { key: "others", header: "Open on item", cell: (r) => (r.open_reports_on_target > 1 ? <Badge tone="negative">{r.open_reports_on_target}</Badge> : r.open_reports_on_target), hideOnMobile: true },
  { key: "when", header: "Reported", cell: (r) => ago(r.created_at) },
  { key: "status", header: "Status", cell: (r) => <StatusBadge status={r.status} /> },
];

export default function ReportsPage() {
  const { values, offset, set } = useUrlState({ status: "open", target_type: "", target_id: "" });
  const list = usePage<AdminReport>("/admin/reports", { status: values.status, target_type: values.target_type || null, target_id: values.target_id || null }, offset);
  return (
    <>
      <PageHeader title="User reports" description="Things users flagged. Look at the item, act on it from its own page if needed, then mark the report actioned or dismissed." />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.status} onChange={(v) => set({ status: v })} options={[{ value: "open", label: "Open" }, { value: "actioned", label: "Actioned" }, { value: "dismissed", label: "Dismissed" }, { value: "all", label: "All" }]} />
            <div className="flex flex-1 justify-end">
              <FilterSelect label="About" value={values.target_type} onChange={(v) => set({ target_type: v })} options={TARGETS.map((t) => ({ value: t, label: label(t) }))} />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(r) => r.id}
          rowHref={(r) => `/reports/${r.id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: values.status === "open" ? "No open reports" : "Nothing here", message: "Users can report listings, products, craftsmen, jobs, accounts and reviews." }}
        />
      </ListCard>
    </>
  );
}
