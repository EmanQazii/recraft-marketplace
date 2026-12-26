"use client";

import { useQueryClient } from "@tanstack/react-query";
import { LogOut, Menu, X } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { setUnauthenticatedHandler } from "@/lib/api/client";
import type { Overview, User } from "@/lib/api/types";
import { useApi } from "@/lib/hooks/use-api";
import { useHydrated } from "@/lib/hooks/use-hydrated";
import { titleFor } from "./nav";
import { Sidebar } from "./sidebar";
import { ThemeToggle } from "./theme-toggle";

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const client = useQueryClient();
  const [drawer, setDrawer] = useState(false);
  const hydrated = useHydrated();
  const me = useApi<User>("/me");
  const overview = useApi<Overview>("/admin/overview", undefined, { refetchInterval: 60_000 });

  useEffect(() => {
    setUnauthenticatedHandler(() => {
      client.clear();
      router.replace(`/login?next=${encodeURIComponent(window.location.pathname + window.location.search)}`);
    });
  }, [client, router]);

  useEffect(() => setDrawer(false), [pathname]);

  return (
    <div className="min-h-dvh md:pl-[72px] xl:pl-64">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[72px] md:block xl:w-64">
        <Sidebar overview={overview.data} compact />
      </aside>

      {drawer ? (
        <div className="fixed inset-0 z-40 md:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <div className="absolute inset-0 bg-overlay" onClick={() => setDrawer(false)} />
          <div className="absolute inset-y-0 left-0 w-72 max-w-[85vw] shadow-pop">
            <button onClick={() => setDrawer(false)} className="absolute top-4 right-3 z-10 rounded-lg p-1.5 text-sidebar-text hover:bg-sidebar-active" aria-label="Close navigation">
              <X className="size-5" />
            </button>
            <Sidebar overview={overview.data} onNavigate={() => setDrawer(false)} />
          </div>
        </div>
      ) : null}

      <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-ink-line bg-bg/85 px-4 backdrop-blur-md sm:px-6">
        <button onClick={() => setDrawer(true)} className="-ml-1 rounded-lg p-1.5 text-ink hover:bg-ink-line md:hidden" aria-label="Open navigation">
          <Menu className="size-5" />
        </button>
        <p className="min-w-0 flex-1 truncate text-sm font-medium text-ink-muted">{titleFor(pathname)}</p>
        <ThemeToggle />
        <AdminMenu user={me.data} />
      </header>

      <main className="mx-auto w-full max-w-[1400px] px-4 py-6 sm:px-8 sm:py-9">
        {/* Pages render after hydration; see useHydrated. The server sends this placeholder. */}
        {hydrated ? children : <div className="h-9 w-64 animate-pulse rounded-[var(--radius-panel)] bg-ink-line" aria-hidden />}
      </main>
    </div>
  );
}

function AdminMenu({ user }: { user?: User }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const client = useQueryClient();

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => !ref.current?.contains(e.target as Node) && setOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);

  async function logout() {
    setBusy(true);
    await fetch("/api/auth/logout", { method: "POST" }).catch(() => undefined);
    client.clear();
    router.replace("/login");
  }

  const initials = (user?.full_name ?? "A").split(/\s+/).map((p) => p[0]).slice(0, 2).join("").toUpperCase();
  return (
    <div className="relative" ref={ref}>
      <button onClick={() => setOpen((o) => !o)} className="flex items-center gap-2 rounded-full p-0.5 pr-2 hover:bg-ink-line" aria-haspopup="menu" aria-expanded={open}>
        <span className="grid size-8 place-items-center rounded-full bg-surface text-xs font-semibold text-primary">{initials}</span>
        <span className="hidden max-w-40 truncate text-sm text-ink lg:inline">{user?.full_name ?? "Admin"}</span>
      </button>
      {open ? (
        <div role="menu" className="absolute right-0 mt-2 w-64 rounded-[var(--radius-panel)] bg-surface p-1.5 text-text shadow-pop">
          <div className="px-3 pt-2 pb-3">
            <p className="truncate text-sm font-medium text-text">{user?.full_name}</p>
            <p className="truncate text-xs text-muted">{user?.email}</p>
          </div>
          <button role="menuitem" onClick={logout} disabled={busy} className="flex w-full items-center gap-2 rounded-lg bg-surface-2 px-3 py-2.5 text-sm text-danger hover:bg-surface-3">
            <LogOut className="size-4" /> {busy ? "Signing out…" : "Sign out"}
          </button>
        </div>
      ) : null}
    </div>
  );
}
