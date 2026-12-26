"use client";

import Link from "next/link";

import { Badge, StatusBadge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue, Panel } from "@/components/ui/card";
import { Timeline } from "@/components/ui/media";
import type { Order } from "@/lib/api/types";
import { dateTime, km, label, mm, num, rs } from "@/lib/format";

/** What was bought, the delivery and the money, for any admin page that shows an order. */
export function OrderItemsCard({ order, title = "Items" }: { order: Order; title?: string }) {
  return (
    <Card>
      <CardHeader
        title={title}
        subtitle={`${label(order.order_type)} order #${order.id}`}
        action={<StatusBadge status={order.status} />}
      />
      <ul className="mt-2 divide-y divide-border px-5 sm:px-6">
        {order.items.map((i) => (
          <li key={i.id} className="flex items-start justify-between gap-3 py-3 text-sm">
            <div className="min-w-0">
              <p className="text-text">
                {i.listing_id ? <Link href={`/listings/${i.listing_id}`} className="hover:underline">{i.title}</Link> : i.product_id ? <Link href={`/products/${i.product_id}`} className="hover:underline">{i.title}</Link> : i.title}
              </p>
              <p className="mt-0.5 text-[13px] text-muted">
                {i.quantity} × {rs(i.unit_price)}
                {i.length_mm ? ` · ${mm(i.length_mm, i.width_mm, i.thickness_mm)}` : ""}
                {i.grade ? ` · ${label(i.grade)}` : ""}
              </p>
            </div>
            <span className="shrink-0 font-medium text-text tabular-nums">{rs(i.line_total)}</span>
          </li>
        ))}
      </ul>
      <div className="mx-3 mt-1 mb-3 space-y-1.5 rounded-[var(--radius-panel)] bg-surface-2 px-4 py-3 text-sm">
        <Row k="Items" v={rs(order.items_total)} />
        <Row k={`Delivery (${label(order.delivery_method)})`} v={rs(order.delivery_fee)} />
        <div className="flex justify-between gap-3 border-t border-border pt-2 font-display text-base text-text">
          <span>Total</span>
          <span className="tabular-nums">{rs(order.total)}</span>
        </div>
      </div>
    </Card>
  );
}

function Row({ k, v }: { k: React.ReactNode; v: React.ReactNode }) {
  return (
    <div className="flex justify-between gap-3 text-muted">
      <span>{k}</span>
      <span className="tabular-nums">{v}</span>
    </div>
  );
}

/** For an admin, order.contact is the provider; pass buyerName when the caller knows it. */
export function OrderFactsCard({ order, buyerName }: { order: Order; buyerName?: string }) {
  return (
    <Card>
      <CardHeader title="Order details" />
      <CardBody>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <Panel title="People">
            <KeyValue
              columns={1}
              items={[
                ["Provider", <span key="p">{order.provider.name} <Badge tone="muted">{order.provider.kind}</Badge></span>],
                ["Provider phone", order.contact?.phone ?? "—"],
                ["Buyer", <Link key="b" href={`/users/${order.buyer_id}`} className="text-primary hover:underline">{buyerName ?? `User #${order.buyer_id}`}</Link>],
                ["Linked job", order.job_id ? <Link key="j" href={`/jobs/${order.job_id}`} className="text-primary hover:underline">Job #{order.job_id}</Link> : "—"],
              ]}
            />
          </Panel>
          <Panel title="Delivery">
            <KeyValue
              columns={1}
              items={[
                ["Method", label(order.delivery_method)],
                ["Ship to", order.ship_to_address ?? "—"],
                ["Distance", order.distance_km != null ? km(order.distance_km) : "—"],
                ["Weight", order.weight_kg != null ? `${num(order.weight_kg, 1)} kg` : "—"],
                ["Vehicle", order.transport_class ? label(order.transport_class) : "—"],
              ]}
            />
          </Panel>
          <Panel title="Dates">
            <KeyValue
              columns={1}
              items={[
                ["Placed", dateTime(order.created_at)],
                ["Confirmed", dateTime(order.confirmed_at)],
                ["Completed", dateTime(order.completed_at)],
                ["Expires", order.completed_at ? "—" : dateTime(order.expires_at)],
              ]}
            />
          </Panel>
        </div>
        {order.buyer_note ? <p className="mt-3 rounded-[var(--radius-panel)] border-l-4 border-info-fill bg-surface-2 px-4 py-3 text-sm text-text"><span className="text-muted">Buyer note: </span>“{order.buyer_note}”</p> : null}
        {order.cancel_reason ? <p className="mt-3 text-sm text-danger">Cancelled: {order.cancel_reason}</p> : null}
      </CardBody>
    </Card>
  );
}

export function StatusHistoryCard({ history, title = "Status history" }: { history: { from_status?: string | null; to_status: string; actor_type: string; note?: string | null; created_at: string }[]; title?: string }) {
  const items = [...history].sort((a, b) => b.created_at.localeCompare(a.created_at));
  return (
    <Card>
      <CardHeader title={title} />
      <CardBody>
        <Timeline
          items={items.map((h) => ({
            at: h.created_at,
            title: (
              <>
                {h.from_status ? `${label(h.from_status)} → ` : ""}
                <strong className="font-medium">{label(h.to_status)}</strong>
                <span className="font-normal text-muted"> by {h.actor_type}</span>
              </>
            ),
            body: h.note ? `“${h.note}”` : undefined,
          }))}
        />
      </CardBody>
    </Card>
  );
}
