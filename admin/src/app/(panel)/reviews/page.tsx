"use client";

import { Badge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, Tabs } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import { Stars } from "@/components/ui/stars";
import type { AdminReview } from "@/lib/api/types";
import { ago } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";

const columns: Column<AdminReview>[] = [
  { key: "rating", header: "Rating", cell: (r) => <Stars rating={r.rating} /> },
  {
    key: "comment",
    header: "Review",
    primary: true,
    cell: (r) => (
      <span className="flex flex-col">
        <span className="line-clamp-2 font-normal text-text">{r.comment || <em className="text-muted">No comment</em>}</span>
        <span className="text-xs font-normal text-muted">
          {r.reviewer_name} · {r.seller_id ? "Seller" : "Craftsman"} ·{" "}
          {r.product_title ?? r.item_title ?? (r.job_id ? `Job #${r.job_id}` : r.order_id ? `Order #${r.order_id}` : "")}
        </span>
      </span>
    ),
  },
  { key: "reply", header: "Reply", cell: (r) => (r.reply ? <Badge tone="info">Replied</Badge> : "—"), hideOnMobile: true },
  { key: "when", header: "Posted", cell: (r) => ago(r.created_at), hideOnMobile: true },
  { key: "state", header: "Shown", cell: (r) => (r.is_removed ? <Badge tone="negative">Hidden</Badge> : <Badge tone="positive">Visible</Badge>) },
];

export default function ReviewsPage() {
  const { values, offset, set } = useUrlState({ hidden: "", max_rating: "", craftsman_id: "", seller_id: "" });
  const list = usePage<AdminReview>(
    "/admin/reviews",
    {
      hidden: values.hidden || null,
      max_rating: values.max_rating || null,
      craftsman_id: values.craftsman_id || null,
      seller_id: values.seller_id || null,
    },
    offset,
  );
  return (
    <>
      <PageHeader title="Reviews" description="Ratings buyers leave for craftsmen (jobs and products) and sellers (materials). Hide a review that breaks the rules; it leaves the public list and the average." />
      <ListCard
        filters={
          <FilterBar>
            <Tabs value={values.hidden} onChange={(v) => set({ hidden: v })} options={[{ value: "", label: "All" }, { value: "false", label: "Visible" }, { value: "true", label: "Hidden" }]} />
            <div className="flex flex-1 justify-end">
              <FilterSelect label="Rating" value={values.max_rating} onChange={(v) => set({ max_rating: v })} allLabel="Any" options={[1, 2, 3, 4].map((n) => ({ value: String(n), label: `${n} star${n > 1 ? "s" : ""} or less` }))} />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(r) => r.id}
          rowHref={(r) => `/reviews/${r.id}`}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: "No reviews here", message: "Reviews appear after completed jobs and orders." }}
        />
      </ListCard>
    </>
  );
}
