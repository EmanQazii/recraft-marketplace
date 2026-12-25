"use client";

import { ArrowRight, Save, Truck } from "lucide-react";
import Link from "next/link";
import { use, useState } from "react";

import { coords, PinMap } from "@/components/map/pin-map";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { Field, Input, Textarea } from "@/components/ui/field";
import { PageHeader } from "@/components/ui/page-header";
import { OrderFactsCard, OrderItemsCard, StatusHistoryCard } from "@/features/orders/order-panels";
import { ApiError } from "@/lib/api/client";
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
        side={
          <>
            <FeeCard t={t} />
            {editable ? <BookingCard key={`${t.transporter_name}-${t.transporter_phone}-${t.notes}`} t={t} /> : null}
            {editable && FLOW[t.status]?.length ? <StatusCard t={t} /> : null}
            {!editable ? (
              <Card>
                <CardHeader title="Booking" />
                <CardBody>
                  <KeyValue columns={1} items={[["Transporter", t.transporter_name ?? "—"], ["Phone", t.transporter_phone ?? "—"], ["Notes", t.notes ?? "—"], ["Last change", dateTime(t.updated_at)]]} />
                </CardBody>
              </Card>
            ) : null}
          </>
        }
      />
    </>
  );
}

function Stop({ title, name, phone, where }: { title: string; name: string; phone: string; where: string }) {
  return (
    <div className="rounded-lg border border-border p-3 text-sm">
      <p className="text-xs text-subtle">{title}</p>
      <p className="font-medium text-text">{name}</p>
      <p className="text-muted"><a href={`tel:${phone}`} className="hover:underline">{phone}</a></p>
      <p className="mt-1 text-xs text-muted">{where}</p>
    </div>
  );
}

function FeeCard({ t }: { t: TransportDetail }) {
  const est = t.estimate_now;
  const canSet = t.order_status === "placed";
  const [fee, setFee] = useState(String(t.final_fee ?? est.fee ?? t.suggested_fee ?? ""));
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const update = useUpdate(t.order_id);
  const n = Number(fee);
  const valid = fee.trim() !== "" && !Number.isNaN(n) && n >= 0 && n <= 1_000_000;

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
    <Card>
      <CardHeader title="Delivery fee" subtitle={canSet ? "A fee different from the order's sends it to the buyer to accept." : "The fee can only be set while the order is placed."} />
      <CardBody className="space-y-4">
        <KeyValue
          columns={1}
          items={[
            ["Fee on the order", <strong key="f">{rs(t.delivery_fee)}</strong>],
            ["Estimate at placement", rs(t.suggested_fee)],
            ["Estimate today", est.fee != null ? `${rs(est.fee)}${est.transport_class ? ` · ${label(est.transport_class)}` : ""}` : "—"],
            ["Final fee", t.final_fee != null ? rs(t.final_fee) : "Not set"],
          ]}
        />
        {Object.keys(est.breakdown ?? {}).length ? (
          <div className="rounded-lg bg-surface-2 p-3 text-xs text-muted">
            <p className="mb-1 font-medium text-text">Today&apos;s formula</p>
            {Object.entries(est.breakdown).map(([k, v]) => (
              <p key={k} className="flex justify-between"><span>{label(k)}</span><span>{rs(v)}</span></p>
            ))}
            {est.reason ? <p className="mt-1">{est.reason}</p> : null}
          </div>
        ) : est.reason ? <p className="text-xs text-muted">{est.reason}</p> : null}
        {canSet ? (
          <>
            <Field label="Final fee (Rs)" htmlFor="ff">
              <Input id="ff" inputMode="numeric" value={fee} onChange={(e) => setFee(e.target.value.replace(/\D/g, ""))} />
            </Field>
            <Field label="Note to the buyer" htmlFor="fn" hint="Optional; shown with a new fee.">
              <Textarea id="fn" rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
            </Field>
            {error ? <Notice tone="danger">{error}</Notice> : null}
            <Button variant="primary" className="w-full" icon={<Save className="size-4" />} loading={update.isPending} disabled={!valid} onClick={save}>
              {n === t.delivery_fee ? "Confirm fee" : "Set fee and ask buyer"}
            </Button>
          </>
        ) : null}
      </CardBody>
    </Card>
  );
}

function BookingCard({ t }: { t: TransportDetail }) {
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
    <Card>
      <CardHeader title="Transporter" subtitle="Needed before transport can be marked arranged." />
      <CardBody className="space-y-4">
        <Field label="Name" htmlFor="tn"><Input id="tn" value={name} maxLength={120} onChange={(e) => setName(e.target.value)} /></Field>
        <Field label="Phone" htmlFor="tp" hint="Pakistani mobile, e.g. 03001234567"><Input id="tp" inputMode="tel" value={phone} onChange={(e) => setPhone(e.target.value)} /></Field>
        <Field label="Internal notes" htmlFor="tx"><Textarea id="tx" rows={3} maxLength={1000} value={notes} onChange={(e) => setNotes(e.target.value)} /></Field>
        {error ? <Notice tone="danger">{error}</Notice> : null}
        <Button variant="secondary" className="w-full" icon={<Save className="size-4" />} loading={update.isPending} disabled={!dirty} onClick={save}>Save transporter</Button>
      </CardBody>
    </Card>
  );
}

function StatusCard({ t }: { t: TransportDetail }) {
  const update = useUpdate(t.order_id);
  const [error, setError] = useState<string | null>(null);
  const moves = FLOW[t.status] ?? [];
  const blocked = (to: string) => {
    if (to === "arranged" && !(t.transporter_name && t.transporter_phone)) return "Save the transporter's name and phone first.";
    if (to === "arranged" && !["confirmed", "out_for_delivery"].includes(t.order_status)) return "Wait until the buyer has confirmed the order.";
    if (to === "pending" && t.order_status !== "confirmed") return "Only while the order is confirmed.";
    return null;
  };
  return (
    <Card>
      <CardHeader title="Progress" subtitle={`Transport is ${label(t.status).toLowerCase()}.`} />
      <CardBody className="space-y-2">
        {moves.map((to) => {
          const why = blocked(to);
          return (
            <div key={to}>
              <Button
                variant={to === "pending" ? "ghost" : "primary"}
                className="w-full"
                icon={<Truck className="size-4" />}
                disabled={!!why || update.isPending}
                onClick={() => {
                  setError(null);
                  update.mutateAsync({ status: to }).catch((e) => setError(errorText(e)));
                }}
              >
                {MOVE_LABEL[to]}
              </Button>
              {why ? <p className="mt-1 text-xs text-muted">{why}</p> : null}
            </div>
          );
        })}
        {error ? <Notice tone="danger">{error}</Notice> : null}
        <p className="pt-1 text-xs text-subtle">Both parties get a notification for each change. <Link href={`/activity?entity_type=order`} className="text-primary hover:underline">See the log</Link></p>
      </CardBody>
    </Card>
  );
}
