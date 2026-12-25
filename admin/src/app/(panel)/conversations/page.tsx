"use client";

import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import { Badge } from "@/components/ui/badge";
import type { AdminConversation } from "@/lib/api/types";
import { ago, label, num } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const CONTEXTS = ["order", "job", "listing", "request", "product"];

const columns: Column<AdminConversation>[] = [
  {
    key: "label",
    header: "Conversation",
    primary: true,
    cell: (c) => (
      <span className="flex flex-col">
        <span>{c.context_label}</span>
        <span className="text-xs font-normal text-muted">{c.participants.map((p) => p.name).join(" ↔ ")}</span>
      </span>
    ),
  },
  { key: "about", header: "About", cell: (c) => <Badge tone="muted">{label(c.context_type)} #{c.context_id}</Badge> },
  { key: "count", header: "Messages", cell: (c) => num(c.message_count) },
  { key: "last", header: "Last message", cell: (c) => ago(c.last_message_at) },
];

export default function ConversationsPage() {
  const { values, offset, set } = useUrlState({ context_type: "", context_id: "", user_id: "" });
  const list = usePage<AdminConversation>(
    "/admin/conversations",
    { context_type: values.context_type || null, context_id: values.context_id || null, user_id: values.user_id || null },
    offset,
  );
  const filtered = values.user_id || values.context_id;
  return (
    <>
      <PageHeader title="Conversations" description="Chats between buyers, sellers and craftsmen. Read-only: use them as evidence for disputes and reports." />
      <ListCard
        filters={
          <FilterBar>
            <FilterSelect label="About" value={values.context_type} onChange={(v) => set({ context_type: v, context_id: "" })} options={CONTEXTS.map((c) => ({ value: c, label: label(c) }))} />
            {filtered ? (
              <button className="text-sm text-primary hover:underline" onClick={() => set({ user_id: "", context_id: "" })}>
                Clear {values.user_id ? `user #${values.user_id}` : `${values.context_type} #${values.context_id}`} filter
              </button>
            ) : null}
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(c) => c.id}
          rowHref={(c) => `/conversations/${c.id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: "No conversations", message: "Chats start from listings, products, orders, requests and jobs." }}
        />
      </ListCard>
    </>
  );
}
