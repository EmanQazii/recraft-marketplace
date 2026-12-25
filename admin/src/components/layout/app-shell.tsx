"use client";

import { useQueryClient } from "@tanstack/react-query";
import { LogOut, Menu, X } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { setUnauthenticatedHandler } from "@/lib/api/client";
import type { Overview, User } from "@/lib/api/types";
import { useApi } from "@/lib/hooks/use-api";
import { titleFor } from "./nav";
import { Sidebar } from "./sidebar";
import { ThemeToggle } from "./theme-toggle";

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const client = useQueryClient();
  const [drawer, setDrawer] = useState(false);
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
            <button onClick={() => setDrawer(false)} className="absolute top-4 right-3 z-10 rounded-md p-1 text-sidebar-text hover:bg-white/10" aria-label="Close navigation">
              <X className="size-5" />
            </button>
            <Sidebar overview={overview.data} onNavigate={() => setDrawer(false)} />
          </div>
        </div>
      ) : null}

      <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-border bg-bg/90 px-4 backdrop-blur sm:px-6">
        <button onClick={() => setDrawer(true)} className="-ml-1 rounded-md p-1.5 text-text hover:bg-surface-2 md:hidden" aria-label="Open navigation">
          <Menu className="size-5" />
        </button>
        <p className="min-w-0 flex-1 truncate text-sm font-medium text-muted">{titleFor(pathname)}</p>
        <ThemeToggle />
        <AdminMenu user={me.data} />
      </header>

      <main className="mx-auto w-full max-w-[1400px] px-4 py-5 sm:px-6 sm:py-7">{children}</main>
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
      <button onClick={() => setOpen((o) => !o)} className="flex items-center gap-2 rounded-full p-0.5 pr-2 hover:bg-surface-2" aria-haspopup="menu" aria-expanded={open}>
        <span className="grid size-8 place-items-center rounded-full bg-primary text-xs font-semibold text-on-primary">{initials}</span>
        <span className="hidden max-w-40 truncate text-sm text-text lg:inline">{user?.full_name ?? "Admin"}</span>
      </button>
      {open ? (
        <div role="menu" className="absolute right-0 mt-2 w-64 rounded-xl border border-border bg-surface p-1 shadow-pop">
          <div className="border-b border-border px-3 py-2.5">
            <p className="truncate text-sm font-medium text-text">{user?.full_name}</p>
            <p className="truncate text-xs text-muted">{user?.email}</p>
          </div>
          <button role="menuitem" onClick={logout} disabled={busy} className="mt-1 flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-danger hover:bg-danger-soft">
            <LogOut className="size-4" /> {busy ? "Signing out…" : "Sign out"}
          </button>
        </div>
      ) : null}
    </div>
  );
}
