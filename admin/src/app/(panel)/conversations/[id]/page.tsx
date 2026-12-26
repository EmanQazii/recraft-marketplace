"use client";

import { ExternalLink, Lock } from "lucide-react";
import { use, useMemo } from "react";

import { Badge } from "@/components/ui/badge";
import { ButtonLink } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { DetailLoading } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import { Skeleton } from "@/components/ui/states";
import type { AdminConversation, Message } from "@/lib/api/types";
import { cn } from "@/lib/cn";
import { date, label } from "@/lib/format";
import { useApi } from "@/lib/hooks/use-api";
import { adminHref } from "@/lib/links";

export default function ConversationDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const conv = useApi<AdminConversation>(`/admin/conversations/${id}`);
  // The newest 100 messages; the backend pages with before/after for longer threads.
  const msgs = useApi<Message[]>(`/admin/conversations/${id}/messages`, { limit: 100 });

  const byDay = useMemo(() => {
    const out: { day: string; items: Message[] }[] = [];
    for (const m of [...(msgs.data ?? [])].sort((a, b) => a.id - b.id)) {
      const day = date(m.created_at);
      if (out.at(-1)?.day !== day) out.push({ day, items: [] });
      out.at(-1)!.items.push(m);
    }
    return out;
  }, [msgs.data]);

  if (!conv.data) return <DetailLoading error={conv.error} onRetry={() => conv.refetch()} />;
  const c = conv.data;
  const first = c.participants[0]?.user_id;
  const nameOf = (uid: number) => c.participants.find((p) => p.user_id === uid)?.name ?? `User #${uid}`;
  const href = adminHref(c.context_type, c.context_id);

  return (
    <>
      <PageHeader
        back={{ href: "/conversations", label: "Conversations" }}
        title={c.context_label}
        meta={<><Badge tone="muted">{label(c.context_type)} #{c.context_id}</Badge><Badge tone="muted"><Lock className="mr-1 inline size-3" />Read only</Badge></>}
        actions={href ? <ButtonLink href={href} icon={<ExternalLink className="size-4" />}>Open {label(c.context_type).toLowerCase()}</ButtonLink> : null}
      />
      <Card className="mx-auto max-w-3xl overflow-hidden">
        <CardHeader title={c.participants.map((p) => p.name).join(" ↔ ")} subtitle={`${c.message_count} message${c.message_count === 1 ? "" : "s"}${c.message_count > 100 ? " · showing the latest 100" : ""}`} />
        <div className="max-h-[70vh] space-y-4 overflow-y-auto mx-3 mb-3 rounded-[var(--radius-panel)] bg-field px-4 py-5 sm:px-6">
          {msgs.isLoading ? <Skeleton className="h-40" /> : null}
          {!msgs.isLoading && !byDay.length ? <p className="py-8 text-center text-sm text-muted">No messages yet.</p> : null}
          {byDay.map((g) => (
            <section key={g.day} className="space-y-2">
              <p className="text-center text-xs text-subtle">{g.day}</p>
              {g.items.map((m) => {
                const left = m.sender_id === first;
                return (
                  <div key={m.id} className={cn("flex", left ? "justify-start" : "justify-end")}>
                    <div className={cn("max-w-[85%] rounded-2xl px-3.5 py-2 text-sm sm:max-w-[70%]", left ? "rounded-bl-sm bg-surface-2 text-text" : "rounded-br-sm bg-primary text-on-primary")}>
                      <p className={cn("mb-0.5 text-[11px] font-medium", left ? "text-muted" : "text-on-primary/80")}>{nameOf(m.sender_id)}</p>
                      <p className="whitespace-pre-wrap break-words">{m.body}</p>
                      <p className={cn("mt-0.5 text-right text-[10px]", left ? "text-subtle" : "text-on-primary/70")}>
                        {new Date(m.created_at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}
                        {m.read_at ? " · read" : ""}
                      </p>
                    </div>
                  </div>
                );
              })}
            </section>
          ))}
        </div>
      </Card>
    </>
  );
}
