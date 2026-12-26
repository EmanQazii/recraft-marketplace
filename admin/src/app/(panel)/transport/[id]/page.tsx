"use client";

import { ArrowRight, Check, ChevronDown, Save, Truck } from "lucide-react";
import Link from "next/link";
import { use, useState } from "react";

import { coords, PinMap } from "@/components/map/pin-map";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { Field, Input, Textarea } from "@/components/ui/field";
import { PageHeader } from "@/components/ui/page-header";
import { OrderFactsCard, OrderItemsCard, StatusHistoryCard } from "@/features/orders/order-panels";
import { ApiError } from "@/lib/api/client";
import { cn } from "@/lib/cn";
import type { TransportDetail, TransportUpdateIn } from "@/lib/api/types";
import { dateTime, km, label, num, rs } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";

/** Mirrors backend services/transport.py: the admin-set moves. */
const FLOW: Record<string, ("pending" | "arranged" | "in_transit" | "delivered")[]> = {
  pending: ["arranged"],
  arranged: ["pending", "in_transit"],
  in_transit: ["delivered"],
};
const OPEN_ORDER = ["placed", "fee_revised", "confirmed", "ready", "out_for_delivery"];
const MOVE_LABEL: Record<string, string> = { arranged: "Mark arranged", pending: "Back to pending", in_transit: "Picked up: in transit", delivered: "Mark delivered" };

function useUpdate(orderId: number) {
  return useAction((body: TransportUpdateIn) => api<TransportDetail>(`/admin/transport/${orderId}`, { method: "PUT", body }), {
    success: "Transport updated.",
    invalidate: ["/admin/transport", "/admin/orders", ...ALWAYS],
  });
}

function errorText(e: unknown) {
  if (!(e instanceof ApiError)) return "Could not save.";
  const fe = Object.values(e.fieldErrors);
  const reason = (e.details as { reason?: string } | undefined)?.reason;
  return fe.length ? fe.join(" ") : reason ?? e.message;
}

export default function TransportDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const q = useApi<TransportDetail>(`/admin/transport/${id}`);
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const t = q.data;
  const editable = OPEN_ORDER.includes(t.order_status) && ["pending", "arranged", "in_transit"].includes(t.status);

  return (
    <>
      <PageHeader
        back={{ href: "/transport", label: "Transport" }}
        title={`Order #${t.order_id} transport`}
        meta={
          <>
            <StatusBadge status={t.status} />
            <Badge tone="muted">Order {label(t.order_status)}</Badge>
            {t.transport_class ? <Badge tone="info">{label(t.transport_class)}</Badge> : null}
          </>
        }
      />
      <DetailGrid
        sideFirst
        main={
          <>
            {t.order_status === "disputed" ? <Notice tone="danger" title="Order is disputed">Transport is frozen until the dispute is resolved.</Notice> : null}
            {t.order_status === "fee_revised" ? <Notice tone="info" title="Waiting for the buyer">The buyer has been asked to accept the new fee of {rs(t.delivery_fee)}.</Notice> : null}
            <Card>
              <CardHeader title="Route" subtitle={`${km(t.distance_km)} straight line · ${t.weight_kg != null ? `${num(t.weight_kg, 1)} kg` : "weight unknown"}`} />
              <CardBody className="space-y-4">
                <PinMap
                  className="h-72"
                  line
                  points={[
                    t.pickup_location ? { ...t.pickup_location, label: `Pickup: ${t.provider.name}` } : null,
                    t.dropoff_location ? { ...t.dropoff_location, label: `Drop-off: ${t.buyer.name}` } : null,
                  ]}
                />
                <div className="grid gap-3 sm:grid-cols-[1fr_auto_1fr] sm:items-center">
                  <Stop title="Pickup" name={t.provider.name} phone={t.provider.phone} where={coords(t.pickup_location)} />
                  <ArrowRight className="mx-auto hidden size-4 text-subtle sm:block" />
                  <Stop title="Drop-off" name={t.buyer.name} phone={t.buyer.phone} where={t.dropoff_address ?? coords(t.dropoff_location)} />
                </div>
              </CardBody>
            </Card>
            <OrderItemsCard order={t.order} />
            <OrderFactsCard order={t.order} buyerName={t.buyer.name} />
            <StatusHistoryCard history={t.order.history} title="Order history" />
          </>
        }
        side={<ArrangeCard key={`${t.status}-${t.order_status}-${t.updated_at}`} t={t} editable={editable} />}
      />
    </>
  );
}

function Stop({ title, name, phone, where }: { title: string; name: string; phone: string; where: string }) {
  return (
    <div className="rounded-[var(--radius-panel)] bg-surface-2 p-3.5 text-sm">
      <p className="text-xs text-subtle">{title}</p>
      <p className="font-medium text-text">{name}</p>
      <p className="text-muted"><a href={`tel:${phone}`} className="hover:underline">{phone}</a></p>
      <p className="mt-1 text-xs text-muted">{where}</p>
    </div>
  );
}

/** next = not the step to do now, but it can already be opened. */
type StepState = "done" | "current" | "next" | "locked";

/**
 * Arranging a platform delivery is a sequence: agree the fee, book a transporter, then move
 * the transport along. One card, one open step at a time; finished steps fold to a line.
 */
function ArrangeCard({ t, editable }: { t: TransportDetail; editable: boolean }) {
  const feeState: StepState = t.order_status === "placed" ? "current" : "done";
  const booked = !!(t.transporter_name && t.transporter_phone);
  const bookState: StepState = booked ? "done" : !editable ? "locked" : feeState === "done" ? "current" : "next";
  // The forward move first; "back to pending" last.
  const moves = editable ? [...(FLOW[t.status] ?? [])].sort((a, b) => Number(a === "pending") - Number(b === "pending")) : [];
  const progressLock = !editable
    ? null
    : t.order_status === "placed"
      ? "Set the delivery fee first."
      : t.order_status === "fee_revised"
        ? `Waiting for the buyer to accept ${rs(t.final_fee ?? t.delivery_fee)}.`
        : !booked && t.status === "pending"
          ? "Save the transporter's name and phone first."
          : null;
  const progressState: StepState = t.status === "delivered" || !editable ? "done" : progressLock ? "locked" : "current";
  const first = feeState === "current" ? 1 : bookState === "current" ? 2 : progressState === "current" ? 3 : 0;
  const [open, setOpen] = useState<number>(first);

  const feeSummary =
    t.order_status === "fee_revised"
      ? `${rs(t.final_fee ?? t.delivery_fee)} · waiting for the buyer to accept`
      : `${rs(t.delivery_fee)}${t.order_status === "placed" ? " on the order" : " · agreed"}`;

  return (
    <Card>
      <CardHeader title="Arrange delivery" subtitle={editable ? "Three steps, in order." : `Transport is ${label(t.status).toLowerCase()}. Nothing left to do here.`} />
      <CardBody className="pt-3">
        <ol>
          <Step n={1} title="Delivery fee" state={feeState} summary={feeSummary} open={open === 1} onOpen={feeState === "current" ? () => setOpen(1) : undefined}>
            <FeeStep t={t} />
          </Step>
          <Step
            n={2}
            title="Transporter"
            state={bookState}
            summary={booked ? `${t.transporter_name}, ${t.transporter_phone}` : !editable ? "No transporter recorded" : feeState === "done" ? "Not booked yet" : "Not booked yet. You can book one now or after the fee."}
            open={open === 2}
            onOpen={editable ? () => setOpen(2) : undefined}
            openLabel="Change"
          >
            <BookingStep t={t} />
          </Step>
          <Step
            n={3}
            title="Progress"
            state={progressState}
            summary={progressLock ?? `Transport is ${label(t.status).toLowerCase()}${t.status !== "delivered" && t.updated_at ? `, since ${dateTime(t.updated_at)}` : ""}`}
            open={open === 3 && moves.length > 0}
            onOpen={progressState === "current" ? () => setOpen(3) : undefined}
            last
          >
            <ProgressStep t={t} moves={moves} />
          </Step>
        </ol>
        <p className="mt-4 text-[13px] text-subtle">
          Both parties get a notification for each change.{" "}
          <Link href={`/activity?entity_type=order`} className="text-primary hover:underline">
            See the log
          </Link>
        </p>
      </CardBody>
    </Card>
  );
}

function Step({
  n,
  title,
  state,
  summary,
  open,
  onOpen,
  openLabel = "Open",
  last,
  children,
}: {
  n: number;
  title: string;
  state: StepState;
  summary: React.ReactNode;
  open: boolean;
  onOpen?: () => void;
  openLabel?: string;
  last?: boolean;
  children: React.ReactNode;
}) {
  return (
    <li className="relative flex gap-3.5 pb-5 last:pb-0">
      {!last ? <span className="absolute top-9 bottom-1 left-[15px] w-0.5 rounded-full bg-surface-3" aria-hidden /> : null}
      <span
        className={cn(
          "relative grid size-8 shrink-0 place-items-center rounded-full text-sm font-semibold",
          state === "done" && "bg-success-fill text-on-fill",
          state === "current" && "bg-primary text-on-primary",
          (state === "locked" || state === "next") && "bg-surface-3 text-muted",
        )}
        aria-hidden
      >
        {state === "done" ? <Check className="size-4" strokeWidth={3} /> : n}
      </span>
      <div className="min-w-0 flex-1 pt-1">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <p className={cn("text-sm font-medium", state === "locked" ? "text-muted" : "text-text")}>
              {title}
              <span className="sr-only">{state === "done" ? " (done)" : state === "current" ? " (to do now)" : state === "next" ? " (can be done now)" : " (not yet)"}</span>
            </p>
            {!open ? <p className="mt-0.5 text-[13px] text-muted">{summary}</p> : null}
          </div>
          {!open && onOpen && state !== "locked" ? (
            <button onClick={onOpen} className="shrink-0 rounded-full px-2.5 py-1 text-[13px] font-medium text-primary hover:bg-surface-2">
              {state === "done" ? openLabel : "Open"}
            </button>
          ) : null}
        </div>
        {open ? <div className="mt-3 space-y-4">{children}</div> : null}
      </div>
    </li>
  );
}

function FeeStep({ t }: { t: TransportDetail }) {
  const est = t.estimate_now;
  const [fee, setFee] = useState(String(t.final_fee ?? est.fee ?? t.suggested_fee ?? ""));
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const update = useUpdate(t.order_id);
  const n = Number(fee);
  const valid = fee.trim() !== "" && !Number.isNaN(n) && n >= 0 && n <= 1_000_000;
  const changed = n !== t.delivery_fee;

  async function save() {
    setError(null);
    try {
      await update.mutateAsync({ final_fee: n, note: note.trim() || null });
      setNote("");
    } catch (e) {
      setError(errorText(e));
    }
  }

  return (
    <>
      <div className="grid grid-cols-2 gap-2">
        <Figure label="On the order" value={rs(t.delivery_fee)} />
        <Figure label="Estimate today" value={est.fee != null ? rs(est.fee) : "—"} hint={est.transport_class ? label(est.transport_class) : undefined} />
      </div>
      {Object.keys(est.breakdown ?? {}).length || est.reason ? (
        <details className="group rounded-[var(--radius-panel)] bg-surface-2 text-[13px] text-muted">
          <summary className="flex cursor-pointer list-none items-center justify-between px-3.5 py-2.5 font-medium text-text [&::-webkit-details-marker]:hidden">
            How the estimate was worked out
            <ChevronDown className="size-4 text-subtle transition-transform group-open:rotate-180" aria-hidden />
          </summary>
          <div className="space-y-1 px-3.5 pb-3">
            {Object.entries(est.breakdown ?? {}).map(([k, v]) => (
              <p key={k} className="flex justify-between gap-3">
                <span>{label(k)}</span>
                <span className="tabular-nums">{rs(v)}</span>
              </p>
            ))}
            {est.reason ? <p className="pt-1 text-subtle">{est.reason}</p> : null}
          </div>
        </details>
      ) : null}
      <Field label="Final fee" htmlFor="ff" hint={changed && valid ? "Different from the order: the buyer is asked to accept it." : "Same as the order: this confirms it."}>
        <Input id="ff" prefix="Rs" inputMode="numeric" value={fee} onChange={(e) => setFee(e.target.value.replace(/\D/g, ""))} />
      </Field>
      {changed ? (
        <Field label="Note to the buyer" htmlFor="fn" hint="Optional. Shown with the new fee.">
          <Textarea id="fn" rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Why the fee changed…" />
        </Field>
      ) : null}
      {error ? <Notice tone="danger">{error}</Notice> : null}
      <Button variant="primary" className="w-full" icon={<Save className="size-4" />} loading={update.isPending} disabled={!valid} onClick={save}>
        {changed ? "Set fee and ask buyer" : "Confirm fee"}
      </Button>
    </>
  );
}

function Figure({ label: name, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-[var(--radius-panel)] bg-surface-2 px-3.5 py-2.5">
      <p className="text-[13px] text-subtle">{name}</p>
      <p className="font-display text-lg tabular-nums">{value}</p>
      {hint ? <p className="text-xs text-muted">{hint}</p> : null}
    </div>
  );
}

function BookingStep({ t }: { t: TransportDetail }) {
  const [name, setName] = useState(t.transporter_name ?? "");
  const [phone, setPhone] = useState(t.transporter_phone ?? "");
  const [notes, setNotes] = useState(t.notes ?? "");
  const [error, setError] = useState<string | null>(null);
  const update = useUpdate(t.order_id);
  const dirty = name !== (t.transporter_name ?? "") || phone !== (t.transporter_phone ?? "") || notes !== (t.notes ?? "");

  async function save() {
    setError(null);
    const body: TransportUpdateIn = {};
    if (name !== (t.transporter_name ?? "")) body.transporter_name = name.trim() || null;
    if (phone !== (t.transporter_phone ?? "")) body.transporter_phone = phone.trim() || null;
    if (notes !== (t.notes ?? "")) body.notes = notes.trim() || null;
    try {
      await update.mutateAsync(body);
    } catch (e) {
      setError(errorText(e));
    }
  }

  return (
    <>
      <Field label="Name" htmlFor="tn">
        <Input id="tn" value={name} maxLength={120} onChange={(e) => setName(e.target.value)} placeholder="e.g. Akram Loader Service" />
      </Field>
      <Field label="Phone" htmlFor="tp" hint="Pakistani mobile, e.g. 03001234567">
        <Input id="tp" inputMode="tel" value={phone} onChange={(e) => setPhone(e.target.value)} />
      </Field>
      <Field label="Internal notes" htmlFor="tx" hint="Only admins see these.">
        <Textarea id="tx" rows={2} maxLength={1000} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </Field>
      {error ? <Notice tone="danger">{error}</Notice> : null}
      <Button variant="primary" className="w-full" icon={<Save className="size-4" />} loading={update.isPending} disabled={!dirty} onClick={save}>
        Save transporter
      </Button>
    </>
  );
}

function ProgressStep({ t, moves }: { t: TransportDetail; moves: string[] }) {
  const update = useUpdate(t.order_id);
  const [error, setError] = useState<string | null>(null);
  const blocked = (to: string) => {
    if (to === "arranged" && !(t.transporter_name && t.transporter_phone)) return "Save the transporter's name and phone first.";
    if (to === "arranged" && !["confirmed", "out_for_delivery"].includes(t.order_status)) return "Wait until the buyer has confirmed the order.";
    if (to === "pending" && t.order_status !== "confirmed") return "Only while the order is confirmed.";
    return null;
  };
  return (
    <>
      <p className="text-[13px] text-muted">Transport is {label(t.status).toLowerCase()}.</p>
      {moves.map((to) => {
        const why = blocked(to);
        return (
          <div key={to}>
            <Button
              variant={to === "pending" ? "secondary" : "primary"}
              className="w-full"
              icon={<Truck className="size-4" />}
              disabled={!!why || update.isPending}
              onClick={() => {
                setError(null);
                update.mutateAsync({ status: to as TransportUpdateIn["status"] }).catch((e) => setError(errorText(e)));
              }}
            >
              {MOVE_LABEL[to]}
            </Button>
            {why ? <p className="mt-1.5 text-[13px] text-muted">{why}</p> : null}
          </div>
        );
      })}
      {error ? <Notice tone="danger">{error}</Notice> : null}
    </>
  );
}
