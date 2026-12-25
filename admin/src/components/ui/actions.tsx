"use client";

import { useState } from "react";

import { ActionDialog } from "./action-dialog";
import { Button } from "./button";

export type ActionSpec = {
  key: string;
  label: string;
  /** confirm = optional note; reason = required reason (design brief §3). */
  mode: "confirm" | "reason";
  variant?: "primary" | "secondary" | "danger" | "accent";
  icon?: React.ReactNode;
  title?: string;
  description?: React.ReactNode;
  run: (text: string | null) => Promise<unknown>;
};

/** The buttons for an item's actions, each opening its confirm or reason dialog. */
export function ActionButtons({ actions, size = "md", stretch }: { actions: ActionSpec[]; size?: "sm" | "md"; stretch?: boolean }) {
  const [open, setOpen] = useState<ActionSpec | null>(null);
  if (!actions.length) return null;
  return (
    <>
      <div className={stretch ? "grid gap-2" : "flex flex-wrap gap-2"}>
        {actions.map((a) => (
          <Button key={a.key} size={size} variant={a.variant ?? (a.mode === "reason" ? "secondary" : "primary")} icon={a.icon} onClick={() => setOpen(a)}>
            {a.label}
          </Button>
        ))}
      </div>
      <ActionDialog
        open={!!open}
        onClose={() => setOpen(null)}
        mode={open?.mode ?? "confirm"}
        title={open?.title ?? open?.label ?? ""}
        description={open?.description}
        confirmLabel={open?.label ?? "Confirm"}
        danger={open?.variant === "danger" || open?.mode === "reason"}
        onConfirm={async (text) => open?.run(text)}
      />
    </>
  );
}
