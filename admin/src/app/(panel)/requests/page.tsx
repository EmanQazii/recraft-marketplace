"use client";

import { Badge, StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, SearchBox, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import { VisibilityBadge } from "@/features/requests/visibility-badge";
import type { AdminRequestRow } from "@/lib/api/types";
import { ago, date, label, rs } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const columns: Column<AdminRequestRow>[] = [
  {
    key: "title",
    header: "Request",
    primary: true,
    cell: (r) => (
      <span className="flex flex-col">
        <span>#{r.id} · {r.title}</span>
        <span className="text-xs font-normal text-muted">{label(r.request_type)} · {label(r.material_mode)}{r.budget ? ` · budget ${rs(r.budget)}` : ""}</span>
      </span>
    ),
  },
  { key: "customer", header: "Customer", cell: (r) => r.customer.name },
  { key: "visibility", header: "Visibility", cell: (r) => <VisibilityBadge visibility={r.visibility} /> },
  {
    key: "quotes",
    header: "Quotes",
    cell: (r) => (
      <span className="whitespace-nowrap">
        {r.quote_count}
        <span className="text-muted"> / {r.visibility === "open" ? `${r.invitation_count} joined` : `${r.invitation_count} invited`}</span>
      </span>
    ),
  },
  { key: "board", header: "On board until", cell: (r) => (r.open_until ? date(r.open_until) : "—"), hideOnMobile: true },
  { key: "when", header: "Posted", cell: (r) => ago(r.created_at), hideOnMobile: true },
  { key: "status", header: "Status", cell: (r) => <span className="inline-flex items-center gap-1.5"><StatusBadge status={r.status} />{r.job_id ? <Badge tone="info">Job #{r.job_id}</Badge> : null}</span> },
];

export default function RequestsPage() {
  const { values, offset, set } = useUrlState({ status: "", visibility: "", type: "", q: "", customer_id: "", craftsman_id: "" });
  const list = usePage<AdminRequestRow>(
    "/admin/requests",
    { status: values.status || null, visibility: values.visibility || null, type: values.type || null, q: values.q || null, customer_id: values.customer_id || null, craftsman_id: values.craftsman_id || null },
    offset,
  );
  return (
    <>
      <PageHeader title="Project requests" description="Buyers asking craftsmen to build something: invited craftsmen, or a public job posted to every craftsman nearby. Read-only." />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.visibility} onChange={(v) => set({ visibility: v })} options={[{ value: "", label: "All" }, { value: "open", label: "Public jobs" }, { value: "direct", label: "Invited craftsmen" }]} />
            <div className="flex flex-1 flex-col gap-2 sm:flex-row sm:flex-wrap sm:justify-end">
              <FilterSelect label="Status" value={values.status} onChange={(v) => set({ status: v })} options={["open", "accepted", "closed", "expired", "cancelled"].map((s) => ({ value: s, label: label(s) }))} />
              <FilterSelect label="Type" value={values.type} onChange={(v) => set({ type: v })} options={[{ value: "template", label: "From a template" }, { value: "custom", label: "Custom" }]} />
              <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Title or customer" />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable columns={columns} rows={list.data?.items} rowKey={(r) => r.id} rowHref={(r) => `/requests/${r.id}`} loading={list.isFetching} error={list.error} onRetry={() => list.refetch()} empty={{ title: "No requests match", message: "Requests come from “Get it built” in the app." }} />
      </ListCard>
    </>
  );
}
