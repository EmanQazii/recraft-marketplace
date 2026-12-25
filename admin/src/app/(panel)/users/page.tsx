"use client";

import { Badge, StatusBadge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, SearchBox } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminUser } from "@/lib/api/types";
import { ago, date } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const columns: Column<AdminUser>[] = [
  {
    key: "name",
    header: "User",
    primary: true,
    cell: (u) => (
      <span className="flex flex-col">
        <span>{u.full_name}</span>
        <span className="text-xs font-normal text-muted">{u.email}</span>
      </span>
    ),
  },
  { key: "phone", header: "Phone", cell: (u) => u.phone, hideOnMobile: true },
  {
    key: "roles",
    header: "Roles",
    cell: (u) => (
      <span className="flex flex-wrap gap-1">
        {u.is_admin ? <Badge tone="accent">Admin</Badge> : null}
        {u.seller_status ? <Badge tone="info">Seller · {u.seller_status}</Badge> : null}
        {u.craftsman_status ? <Badge tone="info">Craftsman · {u.craftsman_status}</Badge> : null}
        {!u.is_admin && !u.seller_status && !u.craftsman_status ? <Badge tone="muted">Buyer</Badge> : null}
      </span>
    ),
  },
  { key: "joined", header: "Joined", cell: (u) => date(u.created_at), hideOnMobile: true },
  { key: "last", header: "Last sign-in", cell: (u) => ago(u.last_login_at) },
  { key: "status", header: "Account", cell: (u) => <StatusBadge status={u.is_active ? "active" : "deactivated"} /> },
];

export default function UsersPage() {
  const { values, offset, set } = useUrlState({ q: "", active: "", admin: "" });
  const list = usePage<AdminUser>(
    "/admin/users",
    { q: values.q || null, is_active: values.active || null, is_admin: values.admin || null },
    offset,
  );
  return (
    <>
      <PageHeader title="Users" description="Every ReCraft account. Deactivating signs the person out and blocks sign-in." />
      <ListCard
        filters={
          <FilterBar>
            <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Search name, email or phone" />
            <FilterSelect label="Account" value={values.active} onChange={(v) => set({ active: v })} options={[{ value: "true", label: "Active" }, { value: "false", label: "Deactivated" }]} />
            <FilterSelect label="Admins" value={values.admin} onChange={(v) => set({ admin: v })} options={[{ value: "true", label: "Admins only" }, { value: "false", label: "Non-admins" }]} />
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable columns={columns} rows={list.data?.items} rowKey={(u) => u.id} rowHref={(u) => `/users/${u.id}`} loading={list.isFetching} error={list.error} onRetry={() => list.refetch()} empty={{ title: "No users match", message: "Try a different search." }} />
      </ListCard>
    </>
  );
}
