"use client";

import { Monitor, Moon, Sun } from "lucide-react";

import { cn } from "@/lib/cn";
import { useTheme } from "@/theme/theme-provider";
import type { ThemeChoice } from "@/theme/theme";

const OPTIONS: { value: ThemeChoice; label: string; icon: typeof Sun }[] = [
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
  { value: "system", label: "System", icon: Monitor },
];

export function ThemeToggle() {
  const { choice, setChoice } = useTheme();
  return (
    <div className="flex rounded-full border border-border bg-surface-2 p-0.5" role="radiogroup" aria-label="Colour theme">
      {OPTIONS.map(({ value, label, icon: Icon }) => (
        <button
          key={value}
          role="radio"
          aria-checked={choice === value}
          title={label}
          onClick={() => setChoice(value)}
          className={cn("grid size-7 place-items-center rounded-full text-muted transition-colors", choice === value && "bg-surface text-primary shadow-card")}
        >
          <Icon className="size-4" aria-hidden />
          <span className="sr-only">{label}</span>
        </button>
      ))}
    </div>
  );
}
