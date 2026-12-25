"use client";

import { useEffect, useState } from "react";

import { ApiError } from "@/lib/api/client";
import { Button } from "./button";
import { Field, Textarea } from "./field";
import { Modal } from "./modal";

export const REASON_MIN = 3;
export const REASON_MAX = 500;

/**
 * The two dialogs every admin action uses (design brief §3):
 *  - "confirm": an optional note (approve, publish, unhide, activate, dismiss);
 *  - "reason": a required reason of 3–500 characters, shown to the user (reject, remove,
 *    suspend, deactivate, hide, resolve).
 * onConfirm receives the trimmed text (or null for an empty note) and may throw an ApiError,
 * which is shown in the dialog.
 */
export function ActionDialog({
  open,
  onClose,
  mode,
  title,
  description,
  confirmLabel,
  danger,
  fieldLabel,
  placeholder,
  onConfirm,
}: {
  open: boolean;
  onClose: () => void;
  mode: "confirm" | "reason";
  title: string;
  description?: React.ReactNode;
  confirmLabel: string;
  danger?: boolean;
  fieldLabel?: string;
  placeholder?: string;
  onConfirm: (text: string | null) => Promise<unknown>;
}) {
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (open) {
      setText("");
      setError(null);
    }
  }, [open]);

  const trimmed = text.trim();
  const tooShort = mode === "reason" && trimmed.length < REASON_MIN;

  async function submit() {
    if (tooShort) {
      setError(`Give a reason of at least ${REASON_MIN} characters.`);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onConfirm(trimmed || null);
      onClose();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "The action failed. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={busy ? () => undefined : onClose}
      title={title}
      description={description}
      footer={
        <>
          <Button onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button variant={danger ? "danger" : "primary"} onClick={submit} loading={busy}>
            {confirmLabel}
          </Button>
        </>
      }
    >
      <Field
        label={fieldLabel ?? (mode === "reason" ? "Reason" : "Note (optional)")}
        hint={mode === "reason" ? `Shown to the user. ${trimmed.length}/${REASON_MAX}` : "Kept in the activity log."}
        error={error}
        htmlFor="action-text"
      >
        <Textarea
          id="action-text"
          value={text}
          maxLength={REASON_MAX}
          placeholder={placeholder ?? (mode === "reason" ? "Explain what needs to change…" : "Add a note for the log…")}
          onChange={(e) => setText(e.target.value)}
          invalid={!!error}
        />
      </Field>
    </Modal>
  );
}
