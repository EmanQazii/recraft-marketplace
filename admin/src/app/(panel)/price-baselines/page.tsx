"use client";

import { Pencil, Plus } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable, type Column } from "@/components/ui/data-table";
import { FilterBar, FilterSelect, SearchBox } from "@/components/ui/filters";
import { ListCard } from "@/components/ui/list-card";
import { PageHeader } from "@/components/ui/page-header";
import type { PriceBaseline } from "@/lib/api/types";
import { ago, date, rs } from "@/lib/format";
import { PAGE_SIZE, usePage } from "@/lib/hooks/use-api";
import { useMaterialTypes } from "@/lib/hooks/use-reference";
import { useUrlState } from "@/lib/hooks/use-url-state";
import { BaselineForm } from "./baseline-form";

export default function PriceBaselinesPage() {
  const { values, offset, set } = useUrlState({ q: "", is_verified: "", material_type_id: "" });
  const types = useMaterialTypes();
  const list = usePage<PriceBaseline>(
    "/admin/price-baselines",
    { q: values.q || null, is_verified: values.is_verified || null, material_type_id: values.material_type_id || null },
    offset,
  );
  // null = closed; "new" = add; a baseline = edit. The key remounts the form with fresh values.
  const [editing, setEditing] = useState<PriceBaseline | "new" | null>(null);

  const columns: Column<PriceBaseline>[] = [
    {
      key: "name",
      header: "Baseline",
      primary: true,
      cell: (b) => (
        <span className="flex flex-col">
          <span>{b.name}</span>
          <span className="font-mono text-xs font-normal text-muted">{b.key}</span>
        </span>
      ),
    },
    { key: "type", header: "Material", cell: (b) => (b.material_type_id ? types.name(b.material_type_id) : "—"), hideOnMobile: true },
    { key: "thickness", header: "Thickness", cell: (b) => (b.thickness_mm ? `${b.thickness_mm} mm` : "—"), hideOnMobile: true },
    {
      key: "price",
      header: "Price",
      cell: (b) => (
        <span className="whitespace-nowrap">
          {rs(b.unit_price)} <span className="text-muted">/ {b.unit}</span>
          {b.sheet_length_mm ? <span className="block text-xs text-subtle">{b.sheet_length_mm} × {b.sheet_width_mm} mm</span> : null}
        </span>
      ),
    },
    {
      key: "verified",
      header: "Checked",
      cell: (b) => (b.is_verified ? <Badge tone="positive" className="whitespace-nowrap">Verified {date(b.verified_at)}</Badge> : <Badge tone="waiting">Estimate</Badge>),
    },
    { key: "source", header: "Source", cell: (b) => <span className="text-muted">{b.source ?? "—"}</span>, hideOnMobile: true },
    { key: "updated", header: "Updated", cell: (b) => ago(b.updated_at), hideOnMobile: true },
    {
      key: "edit",
      header: <span className="sr-only">Edit</span>,
      className: "w-12 text-right",
      cell: (b) => (
        <Button size="sm" variant="ghost" icon={<Pencil className="size-4" />} onClick={() => setEditing(b)} aria-label={`Edit ${b.name}`}>
          <span className="md:sr-only">Edit</span>
        </Button>
      ),
    },
  ];

  return (
    <>
      <PageHeader
        title="Price baselines"
        description="Shop prices for new material. Plans compare against them to show savings; unverified prices are shown to buyers as estimates."
        actions={<Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setEditing("new")}>Add baseline</Button>}
      />
      <ListCard
        filters={
          <FilterBar>
            <SearchBox value={values.q} onChange={(v) => set({ q: v })} placeholder="Key or name" />
            <div className="flex flex-1 flex-col gap-2 sm:flex-row sm:justify-end">
              <FilterSelect label="Checked" value={values.is_verified} onChange={(v) => set({ is_verified: v })} options={[{ value: "true", label: "Verified" }, { value: "false", label: "Estimates" }]} />
              <FilterSelect label="Material" value={values.material_type_id} onChange={(v) => set({ material_type_id: v })} options={types.types.map((t) => ({ value: String(t.id), label: `${t.category} · ${t.name}` }))} />
            </div>
          </FilterBar>
        }
        page={list.data ? { total: list.data.total, limit: PAGE_SIZE, offset, onChange: (o) => set({ offset: o }) } : undefined}
      >
        <DataTable
          columns={columns}
          rows={list.data?.items}
          rowKey={(b) => b.id}
          loading={list.isFetching}
          error={list.error}
          onRetry={() => list.refetch()}
          empty={{ title: "No baselines match", message: "Add one, or clear the filters." }}
        />
      </ListCard>
      {editing ? (
        <BaselineForm key={editing === "new" ? "new" : editing.id} open onClose={() => setEditing(null)} baseline={editing === "new" ? null : editing} />
      ) : null}
    </>
  );
}
