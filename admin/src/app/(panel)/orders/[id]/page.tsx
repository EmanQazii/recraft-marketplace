"use client";

import { MessagesSquare, Truck, Gavel } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { coords, PinMap } from "@/components/map/pin-map";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { ButtonLink } from "@/components/ui/button";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import { OrderFactsCard, OrderItemsCard, StatusHistoryCard } from "@/features/orders/order-panels";
import type { AdminUser, Order } from "@/lib/api/types";
import { dateTime, label, rs } from "@/lib/format";
import { useApi } from "@/lib/hooks/use-api";

export default function OrderDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const q = useApi<Order>(`/admin/orders/${id}`);
  // OrderOut names the provider for an admin viewer; the buyer's name comes from their account.
  const buyer = useApi<AdminUser>(q.data ? `/admin/users/${q.data.buyer_id}` : null);
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const o = q.data;
  const buyerName = buyer.data?.full_name;

  return (
    <>
      <PageHeader
        back={{ href: "/orders", label: "Orders" }}
        title={`Order #${o.id}`}
        meta={<><StatusBadge status={o.status} /><Badge tone="muted">{label(o.order_type)}</Badge><Badge tone="muted">{label(o.delivery_method)}</Badge></>}
        actions={
          <div className="flex flex-wrap gap-2">
            {o.dispute ? <ButtonLink href={`/disputes/${o.dispute.id}`} icon={<Gavel className="size-4" />} variant={o.dispute.status === "open" ? "primary" : "secondary"}>Dispute</ButtonLink> : null}
            {o.delivery_method === "platform_arranged" ? <ButtonLink href={`/transport/${o.id}`} icon={<Truck className="size-4" />}>Transport</ButtonLink> : null}
            <ButtonLink href={`/conversations?context_type=order&context_id=${o.id}`} icon={<MessagesSquare className="size-4" />}>Chats</ButtonLink>
          </div>
        }
      />
      <DetailGrid
        main={
          <>
            {o.dispute?.status === "open" ? <Notice tone="danger" title={`Disputed by the ${o.dispute.raised_by}`}>{o.dispute.reason}</Notice> : null}
            <OrderItemsCard order={o} />
            <OrderFactsCard order={o} buyerName={buyerName} />
            <StatusHistoryCard history={o.history} />
          </>
        }
        side={
          <>
            <Card>
              <CardHeader title="Money" subtitle="Paid in cash or by transfer between the parties" />
              <CardBody>
                <KeyValue columns={1} items={[["Items", rs(o.items_total)], ["Delivery fee", rs(o.delivery_fee)], ["Estimate at placement", rs(o.suggested_fee)], ["Total", <strong key="t">{rs(o.total)}</strong>]]} />
              </CardBody>
            </Card>
            {o.transport ? (
              <Card>
                <CardHeader title="Transport" action={<StatusBadge status={o.transport.status} />} />
                <CardBody>
                  <KeyValue columns={1} items={[["Final fee", o.transport.final_fee != null ? rs(o.transport.final_fee) : "Not set"], ["Transporter", o.transport.transporter_name ?? "—"], ["Phone", o.transport.transporter_phone ?? "—"]]} />
                </CardBody>
              </Card>
            ) : null}
            {o.dispute ? (
              <Card>
                <CardHeader title="Dispute" action={<StatusBadge status={o.dispute.status} />} />
                <CardBody>
                  <KeyValue columns={1} items={[["Raised by", label(o.dispute.raised_by)], ["Opened", dateTime(o.dispute.created_at)], ["Outcome", o.dispute.outcome ? label(o.dispute.outcome) : "—"]]} />
                  <Link href={`/disputes/${o.dispute.id}`} className="mt-3 inline-block text-sm text-primary hover:underline">Open the case</Link>
                </CardBody>
              </Card>
            ) : null}
            <Card>
              <CardHeader title="Ship-to pin" subtitle={coords(o.ship_to_location)} />
              <CardBody><PinMap points={[o.ship_to_location ? { ...o.ship_to_location, label: o.ship_to_address ?? "Ship to" } : null]} /></CardBody>
            </Card>
          </>
        }
      />
    </>
  );
}
