"use client";

import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, SearchBox, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import { Badge, StatusBadge } from "@/components/ui/badge";
import type { ApprovalItem } from "@/lib/api/types";
import { ago, date } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const STATUSES = ["pending", "approved", "rejected", "suspended", "draft"] as const;

const columns: Column<ApprovalItem>[] = [
  {
    key: "name",
    header: "Profile",
    primary: true,
    cell: (r) => (
      <span className="flex flex-col">
        <span>{r.name}</span>
        <span className="text-xs font-normal text-muted">{r.user_full_name} · {r.user_email}</span>
      </span>
    ),
  },
  { key: "kind", header: "Role", cell: (r) => <Badge tone={r.kind === "seller" ? "info" : "accent"}>{r.kind === "seller" ? "Seller" : "Craftsman"}</Badge> },
  { key: "city", header: "City", cell: (r) => r.city ?? "—" },
  { key: "submitted", header: "Submitted", cell: (r) => <span title={date(r.submitted_at)}>{ago(r.submitted_at)}</span> },
  { key: "status", header: "Status", cell: (r) => <StatusBadge status={r.status} /> },
];

export default function ApprovalsPage() {
  const { values, offset, set } = useUrlState({ status: "pending", kind: "", q: "" });
  const list = usePage<ApprovalItem>("/admin/approvals", { status: values.status, kind: values.kind || null, q: values.q || null }, offset);

  return (
    <>
      <PageHeader title="Provider approvals" description="Sellers and craftsmen ask to trade on ReCraft. Check their details and location before approving." />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.status} onChange={(v) => set({ status: v })} options={STATUSES.map((s) => ({ value: s, label: s[0].toUpperCase() + s.slice(1) }))} />
            <div className="flex flex-1 flex-col gap-2 sm:flex-row sm:justify-end">
              <FilterSelect label="Role" value={values.kind} onChange={(v) => set({ kind: v })} options={[{ value: "seller", label: "Sellers" }, { value: "craftsman", label: "Craftsmen" }]} />
              <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Search name or email" />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(r) => `${r.kind}-${r.profile_id}`}
          rowHref={(r) => `/approvals/${r.kind}/${r.profile_id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: values.status === "pending" ? "No profiles waiting" : "No profiles here", message: "Try another status or role." }}
        />
      </ListCard>
    </>
  );
}
