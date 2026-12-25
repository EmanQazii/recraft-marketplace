"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { THEME_KEY, type ThemeChoice } from "./theme";

type ThemeState = { choice: ThemeChoice; resolved: "light" | "dark"; setChoice: (c: ThemeChoice) => void };

const ThemeContext = createContext<ThemeState | null>(null);

function resolve(choice: ThemeChoice): "light" | "dark" {
  if (choice !== "system") return choice;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [choice, setChoiceState] = useState<ThemeChoice>("system");
  const [resolved, setResolved] = useState<"light" | "dark">("light");

  const apply = useCallback((c: ThemeChoice) => {
    const r = resolve(c);
    document.documentElement.dataset.theme = r;
    setResolved(r);
  }, []);

  useEffect(() => {
    const stored = (localStorage.getItem(THEME_KEY) as ThemeChoice | null) ?? "system";
    setChoiceState(stored);
    apply(stored);
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => {
      if ((localStorage.getItem(THEME_KEY) ?? "system") === "system") apply("system");
    };
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, [apply]);

  const setChoice = useCallback(
    (c: ThemeChoice) => {
      localStorage.setItem(THEME_KEY, c);
      setChoiceState(c);
      apply(c);
    },
    [apply],
  );

  return <ThemeContext.Provider value={{ choice, resolved, setChoice }}>{children}</ThemeContext.Provider>;
}

export function useTheme(): ThemeState {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error("useTheme must be used inside ThemeProvider");
  return ctx;
}
