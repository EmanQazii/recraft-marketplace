"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Checkbox, Field, Input, Select } from "@/components/ui/field";
import { Modal } from "@/components/ui/modal";
import { ApiError } from "@/lib/api/client";
import type { PriceBaseline } from "@/lib/api/types";
import { ALWAYS, api, useAction } from "@/lib/hooks/use-api";
import { useMaterialTypes } from "@/lib/hooks/use-reference";

export const UNITS = ["sheet", "piece", "metre", "kg", "litre", "pack", "sqft"] as const;

type Draft = {
  key: string;
  name: string;
  material_type_id: string;
  thickness_mm: string;
  unit: string;
  unit_price: string;
  sheet_length_mm: string;
  sheet_width_mm: string;
  source: string;
  is_verified: boolean;
};

const blank: Draft = { key: "", name: "", material_type_id: "", thickness_mm: "", unit: "sheet", unit_price: "", sheet_length_mm: "", sheet_width_mm: "", source: "", is_verified: false };

function fromBaseline(b: PriceBaseline): Draft {
  const s = (v: number | string | null | undefined) => (v == null ? "" : String(v));
  return {
    key: b.key,
    name: b.name,
    material_type_id: s(b.material_type_id),
    thickness_mm: s(b.thickness_mm),
    unit: b.unit,
    unit_price: s(b.unit_price),
    sheet_length_mm: s(b.sheet_length_mm),
    sheet_width_mm: s(b.sheet_width_mm),
    source: b.source ?? "",
    is_verified: b.is_verified,
  };
}

const intOrNull = (v: string) => (v.trim() === "" ? null : Number(v));

function toBody(d: Draft) {
  return {
    name: d.name.trim(),
    material_type_id: intOrNull(d.material_type_id),
    thickness_mm: intOrNull(d.thickness_mm),
    unit: d.unit,
    unit_price: Number(d.unit_price),
    sheet_length_mm: intOrNull(d.sheet_length_mm),
    sheet_width_mm: intOrNull(d.sheet_width_mm),
    source: d.source.trim() || null,
    is_verified: d.is_verified,
  };
}

/** Add a baseline, or edit one (only the fields that changed are sent). */
export function BaselineForm({ open, onClose, baseline }: { open: boolean; onClose: () => void; baseline: PriceBaseline | null }) {
  const types = useMaterialTypes();
  const [draft, setDraft] = useState<Draft>(baseline ? fromBaseline(baseline) : blank);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const save = useAction(
    (body: Record<string, unknown>) =>
      baseline
        ? api<PriceBaseline>(`/admin/price-baselines/${baseline.id}`, { method: "PUT", body })
        : api<PriceBaseline>("/admin/price-baselines", { method: "POST", body }),
    { success: baseline ? "Baseline saved." : "Baseline added.", invalidate: ["/admin/price-baselines", ...ALWAYS] },
  );
  const set = <K extends keyof Draft>(k: K, v: Draft[K]) => setDraft((d) => ({ ...d, [k]: v }));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErrors({});
    setFormError(null);
    const local: Record<string, string> = {};
    if (!baseline && !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(draft.key)) local.key = "Lower-case letters, numbers and single hyphens, e.g. mdf-18mm-sheet.";
    if (draft.name.trim().length < 3) local.name = "At least 3 characters.";
    if (draft.unit_price.trim() === "" || Number.isNaN(Number(draft.unit_price)) || Number(draft.unit_price) < 0) local.unit_price = "Enter a price in rupees.";
    if (draft.unit === "sheet" && (!draft.sheet_length_mm) !== (!draft.sheet_width_mm)) local.sheet_width_mm = "Give both sheet length and width, or neither.";
    if (Object.keys(local).length) return setErrors(local);

    let body: Record<string, unknown> = toBody(draft);
    if (baseline) {
      const before = toBody(fromBaseline(baseline)) as Record<string, unknown>;
      body = Object.fromEntries(Object.entries(body).filter(([k, v]) => before[k] !== v));
      if (!Object.keys(body).length) return onClose();
    } else {
      body = { key: draft.key, ...body };
    }
    try {
      await save.mutateAsync(body);
      onClose();
    } catch (err) {
      if (err instanceof ApiError) {
        const fe = err.fieldErrors;
        setErrors(fe);
        if (!Object.keys(fe).length || fe.body) setFormError(fe.body ?? err.message);
      } else setFormError("Could not save.");
    }
  }

  const priceChanged = baseline && draft.unit_price !== String(baseline.unit_price);

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={baseline ? `Edit ${baseline.name}` : "Add price baseline"}
      description="Typical shop prices for new material. Plans use them to show how much a buyer saves."
      size="lg"
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>Cancel</Button>
          <Button variant="primary" type="submit" form="baseline-form" loading={save.isPending}>{baseline ? "Save" : "Add baseline"}</Button>
        </>
      }
    >
      <form id="baseline-form" onSubmit={submit} className="grid gap-4 sm:grid-cols-2" noValidate>
        <Field label="Key" htmlFor="bk" error={errors.key} hint={baseline ? "The key cannot change." : "Used by templates to find this price."}>
          <Input id="bk" value={draft.key} disabled={!!baseline} onChange={(e) => set("key", e.target.value.toLowerCase())} invalid={!!errors.key} className="font-mono" />
        </Field>
        <Field label="Name" htmlFor="bn" error={errors.name}>
          <Input id="bn" value={draft.name} onChange={(e) => set("name", e.target.value)} invalid={!!errors.name} />
        </Field>
        <Field label="Material type" htmlFor="bm" error={errors.material_type_id} hint="Leave empty for hardware and finishes.">
          <Select id="bm" value={draft.material_type_id} onChange={(e) => set("material_type_id", e.target.value)}>
            <option value="">None</option>
            {types.types.map((t) => <option key={t.id} value={t.id}>{t.category} · {t.name}</option>)}
          </Select>
        </Field>
        <Field label="Thickness (mm)" htmlFor="bt" error={errors.thickness_mm}>
          <Input id="bt" inputMode="numeric" value={draft.thickness_mm} onChange={(e) => set("thickness_mm", e.target.value.replace(/\D/g, ""))} invalid={!!errors.thickness_mm} />
        </Field>
        <Field label="Unit" htmlFor="bu" error={errors.unit}>
          <Select id="bu" value={draft.unit} onChange={(e) => set("unit", e.target.value)}>
            {UNITS.map((u) => <option key={u} value={u}>{u}</option>)}
          </Select>
        </Field>
        <Field label="Price per unit (Rs)" htmlFor="bp" error={errors.unit_price} hint={priceChanged ? "A new price is marked unverified unless you tick Verified." : undefined}>
          <Input id="bp" inputMode="numeric" value={draft.unit_price} onChange={(e) => set("unit_price", e.target.value.replace(/\D/g, ""))} invalid={!!errors.unit_price} />
        </Field>
        {draft.unit === "sheet" ? (
          <>
            <Field label="Sheet length (mm)" htmlFor="bl" error={errors.sheet_length_mm}>
              <Input id="bl" inputMode="numeric" value={draft.sheet_length_mm} onChange={(e) => set("sheet_length_mm", e.target.value.replace(/\D/g, ""))} placeholder="2440" />
            </Field>
            <Field label="Sheet width (mm)" htmlFor="bw" error={errors.sheet_width_mm}>
              <Input id="bw" inputMode="numeric" value={draft.sheet_width_mm} onChange={(e) => set("sheet_width_mm", e.target.value.replace(/\D/g, ""))} placeholder="1220" />
            </Field>
          </>
        ) : null}
        <Field label="Source" htmlFor="bs" error={errors.source} hint="Shop and date, e.g. Shah Alam Market, Dec 2026." className="sm:col-span-2">
          <Input id="bs" value={draft.source} onChange={(e) => set("source", e.target.value)} />
        </Field>
        <div className="sm:col-span-2">
          <Checkbox label="Verified: I checked this price at a shop" checked={draft.is_verified} onChange={(e) => set("is_verified", e.target.checked)} />
        </div>
        {formError ? <p className="text-sm text-danger sm:col-span-2" role="alert">{formError}</p> : null}
      </form>
    </Modal>
  );
}
