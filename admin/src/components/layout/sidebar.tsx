"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import type { Overview } from "@/lib/api/types";
import { cn } from "@/lib/cn";
import { isActive, NAV } from "./nav";

/**
 * Full sidebar from 1280 px, icons only from 768 to 1279 px; below that it is shown in a
 * drawer (AppShell) with labels.
 */
export function Sidebar({ overview, compact, onNavigate }: { overview?: Overview; compact?: boolean; onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <nav aria-label="Admin sections" className="flex h-full flex-col bg-sidebar text-sidebar-text">
      <div className={cn("flex h-16 shrink-0 items-center gap-2.5 px-5", compact && "xl:px-5 md:justify-center md:px-0 xl:justify-start")}>
        <span className="grid size-8 place-items-center rounded-[9px] bg-primary font-display text-[17px] text-on-primary">R</span>
        <span className={cn("font-display text-[17px]", compact && "md:hidden xl:inline")}>
          ReCraft <span className="font-sans font-normal text-sidebar-muted [font-stretch:100%]">Admin</span>
        </span>
      </div>
      <div className="flex-1 overflow-y-auto px-3 pt-2 pb-6">
        {NAV.map((group) => (
          <div key={group.label} className="mt-5 first:mt-2">
            <p className={cn("mb-1.5 px-3 text-[13px] text-sidebar-muted", compact && "md:hidden xl:block")}>{group.label}</p>
            <ul className="space-y-0.5">
              {group.items.map((item) => {
                const active = isActive(pathname, item.href);
                const count = overview && item.count ? item.count(overview) : 0;
                const Icon = item.icon;
                return (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      onClick={onNavigate}
                      title={item.label}
                      aria-current={active ? "page" : undefined}
                      className={cn(
                        "relative flex h-10 items-center gap-3 rounded-[10px] px-3 text-sm transition-colors",
                        active ? "bg-sidebar-active font-medium text-sidebar-text" : "text-sidebar-text/80 hover:bg-sidebar-active/60 hover:text-sidebar-text",
                        compact && "md:justify-center md:px-0 xl:justify-start xl:px-3",
                      )}
                    >
                      {active ? <span className="absolute top-2 bottom-2 left-0 w-[3px] rounded-full bg-primary" aria-hidden /> : null}
                      <Icon className={cn("size-[18px] shrink-0", active && "text-primary")} aria-hidden />
                      <span className={cn("flex-1 truncate", compact && "md:hidden xl:inline")}>{item.label}</span>
                      {count > 0 ? (
                        <span
                          className={cn(
                            "rounded-full bg-primary px-1.5 text-[11px] leading-5 font-semibold text-on-primary tabular-nums",
                            compact && "md:absolute md:top-0.5 md:right-0.5 md:px-1 md:text-[9px] md:leading-4 xl:static xl:px-1.5 xl:text-[11px] xl:leading-5",
                          )}
                          aria-label={`${count} waiting`}
                        >
                          {count > 99 ? "99+" : count}
                        </span>
                      ) : null}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </div>
    </nav>
  );
}
