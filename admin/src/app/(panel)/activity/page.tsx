"use client";

import { FilterBar, FilterSelect, SearchBox } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import { ErrorState } from "@/components/ui/states";
import type { AdminLog } from "@/lib/api/types";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";
import { LogList } from "./log-list";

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
            <SearchBox value={values.action} onChange={(v) => set({ action: v })} placeholder="Action, e.g. approve" />
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        {list.error ? <ErrorState error={list.error} onRetry={() => list.refetch()} /> : <LogList logs={list.data?.items} loading={list.isLoading} />}
      </ListCard>
    </>
  );
}
