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
    <div className="flex rounded-full bg-ink-line p-1" role="radiogroup" aria-label="Colour theme">
      {OPTIONS.map(({ value, label, icon: Icon }) => (
        <button
          key={value}
          role="radio"
          aria-checked={choice === value}
          title={label}
          onClick={() => setChoice(value)}
          className={cn("grid size-7 place-items-center rounded-full text-ink-muted transition-colors hover:text-ink", choice === value && "bg-surface text-primary hover:text-primary")}
        >
          <Icon className="size-4" aria-hidden />
          <span className="sr-only">{label}</span>
        </button>
      ))}
    </div>
  );
}
