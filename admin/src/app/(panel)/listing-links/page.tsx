"use client";

import { RefreshCw } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { Notice } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import { LogList } from "../activity/log-list";
import type { AdminLog, Page, RefreshOut } from "@/lib/api/types";
import { dateTime } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";

export default function ListingLinksPage() {
  const [result, setResult] = useState<(RefreshOut & { at: string }) | null>(null);
  const history = useApi<Page<AdminLog>>("/admin/logs", { action: "listing_links.refresh", limit: 10 });
  const refresh = useAction(() => api<RefreshOut>("/admin/listing-links/refresh", { method: "POST" }), {
    success: (r) => `Linked ${r.links} listing–project pairs across ${r.templates} templates.`,
    invalidate: ALWAYS,
  });

  return (
    <>
      <PageHeader title="Listing links" description="Which active listings can become which published projects. Shown to buyers as “Can become…” on a listing." />
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,380px)]">
        <div className="space-y-5">
          <Card>
            <CardHeader title="Rebuild links" />
            <CardBody className="space-y-4">
              <p className="text-sm text-muted">
                Links are worked out when a listing goes live. Rebuild them all after you publish or unpublish{" "}
                <Link href="/templates" className="text-primary hover:underline">templates</Link> or change{" "}
                <Link href="/price-baselines" className="text-primary hover:underline">price baselines</Link>, so older listings point to the right projects.
              </p>
              <Button variant="primary" icon={<RefreshCw className={refresh.isPending ? "size-4 animate-spin" : "size-4"} />} disabled={refresh.isPending} onClick={() => refresh.mutateAsync(undefined).then((r) => setResult({ ...r, at: new Date().toISOString() }), () => undefined)}>
                {refresh.isPending ? "Rebuilding…" : "Rebuild all links"}
              </Button>
              {refresh.error ? <Notice tone="danger" title="Rebuild failed">{refresh.error.message}</Notice> : null}
              {result ? (
                <div className="rounded-lg border border-border bg-surface-2 p-4">
                  <KeyValue columns={3} items={[["Published templates", result.templates], ["Links", result.links], ["Finished", dateTime(result.at)]]} />
                </div>
              ) : null}
            </CardBody>
          </Card>
        </div>
        <Card>
          <CardHeader title="Recent rebuilds" />
          <LogList logs={history.data?.items} loading={history.isLoading} />
        </Card>
      </div>
    </>
  );
}
