"use client";

import { FilterBar, FilterSelect } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import { ErrorState } from "@/components/ui/states";
import type { AdminLog } from "@/lib/api/types";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";
import { LogList } from "./log-list";

/** The backend filters on the exact action name, so offer the ones it writes. */
const ACTIONS = [
  ...["seller_profile", "craftsman_profile"].flatMap((e) => ["approve", "reject", "suspend", "unsuspend"].map((v) => `${e}.${v}`)),
  "user.activate", "user.deactivate", "setting.update",
  "listing.approve", "listing.reject", "listing.remove",
  "product.approve", "product.reject", "product.remove",
  "portfolio_item.approve", "portfolio_item.reject",
  "template.publish", "template.unpublish",
  "price_baseline.create", "price_baseline.update", "listing_links.refresh",
  "order_dispute.resolve", "job_dispute.resolve", "transport.update",
  "review.hide", "review.unhide", "report.resolve", "report.dismiss",
];

const ENTITIES = ["seller_profile", "craftsman_profile", "listing", "product", "portfolio_item", "template", "price_baseline", "user", "system_setting", "order", "job", "review", "report"];

export default function ActivityPage() {
  const { values, offset, set } = useUrlState({ entity_type: "", action: "" });
  const list = usePage<AdminLog>("/admin/logs", { entity_type: values.entity_type || null, action: values.action || null }, offset);
  return (
    <>
      <PageHeader title="Activity log" description="Every admin action, newest first. Entries cannot be edited or deleted." />
      <ListCard
        filters={
          <FilterBar>
            <FilterSelect label="Entity" value={values.entity_type} onChange={(v) => set({ entity_type: v })} options={ENTITIES.map((e) => ({ value: e, label: e.replace(/_/g, " ") }))} />
            <FilterSelect label="Action" value={values.action} onChange={(v) => set({ action: v })} options={ACTIONS.map((a) => ({ value: a, label: a.replace(/[._]/g, " ") }))} />
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        {list.error ? <ErrorState error={list.error} onRetry={() => list.refetch()} /> : <LogList logs={list.data?.items} loading={list.isLoading} />}
      </ListCard>
    </>
  );
}
