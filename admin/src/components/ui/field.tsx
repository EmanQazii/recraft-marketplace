import { AlertCircle, ChevronDown } from "lucide-react";
import { forwardRef } from "react";

import { cn } from "@/lib/cn";

/** A filled well: no border, a turmeric ring on focus, a brick ring when invalid. */
const control =
  "w-full rounded-[var(--radius-field)] border-0 bg-field px-3.5 text-sm text-text ring-1 ring-transparent ring-inset placeholder:text-subtle/80 transition-shadow hover:ring-border-strong focus:ring-2 focus:ring-primary focus:outline-none disabled:cursor-not-allowed disabled:opacity-55";
const invalidRing = "ring-2 ring-danger hover:ring-danger focus:ring-danger";

export function Field({
  label,
  hint,
  error,
  htmlFor,
  children,
  className,
}: {
  label?: React.ReactNode;
  hint?: React.ReactNode;
  error?: string | null;
  htmlFor?: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("flex flex-col gap-2", className)}>
      {label ? (
        <label htmlFor={htmlFor} className="text-sm font-medium text-text">
          {label}
        </label>
      ) : null}
      {children}
      {error ? (
        <p className="flex items-start gap-1.5 text-[13px] text-danger" role="alert">
          <AlertCircle className="mt-px size-3.5 shrink-0" aria-hidden />
          {error}
        </p>
      ) : hint ? (
        <p className="text-[13px] text-subtle">{hint}</p>
      ) : null}
    </div>
  );
}

type InputProps = React.InputHTMLAttributes<HTMLInputElement> & {
  invalid?: boolean;
  /** Text shown inside the well before the value, e.g. "Rs". */
  prefix?: string;
  /** Text shown inside the well after the value, e.g. "kg". */
  suffix?: string;
};

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input({ className, invalid, prefix, suffix, ...rest }, ref) {
  const input = (
    <input
      ref={ref}
      className={cn(control, "h-11", invalid && invalidRing, prefix && "pl-11", suffix && "pr-11", className)}
      aria-invalid={invalid || undefined}
      {...rest}
    />
  );
  if (!prefix && !suffix) return input;
  return (
    <div className="relative">
      {prefix ? <span className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-sm text-subtle">{prefix}</span> : null}
      {input}
      {suffix ? <span className="pointer-events-none absolute top-1/2 right-3.5 -translate-y-1/2 text-sm text-subtle">{suffix}</span> : null}
    </div>
  );
});

export const Textarea = forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement> & { invalid?: boolean }>(
  function Textarea({ className, invalid, ...rest }, ref) {
    return (
      <textarea
        ref={ref}
        className={cn(control, "min-h-24 resize-y py-2.5 leading-relaxed", invalid && invalidRing, className)}
        aria-invalid={invalid || undefined}
        {...rest}
      />
    );
  },
);

export const Select = forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement> & { wrapperClassName?: string }>(function Select(
  { className, wrapperClassName, children, ...rest },
  ref,
) {
  return (
    <div className={cn("relative w-full", wrapperClassName)}>
      <select ref={ref} className={cn(control, "h-11 cursor-pointer appearance-none pr-10", className)} {...rest}>
        {children}
      </select>
      <ChevronDown className="pointer-events-none absolute top-1/2 right-3 size-4 -translate-y-1/2 text-subtle" aria-hidden />
    </div>
  );
});

const tick =
  "size-[18px] shrink-0 cursor-pointer appearance-none rounded-[5px] bg-field ring-1 ring-border-strong ring-inset transition-colors checked:bg-primary checked:ring-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary bg-center bg-no-repeat checked:bg-[url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='%231f2318' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3.5 8.5l3 3 6-7'/%3E%3C/svg%3E\")] disabled:cursor-not-allowed disabled:opacity-50";

export function Checkbox({ label, hint, ...rest }: React.InputHTMLAttributes<HTMLInputElement> & { label: React.ReactNode; hint?: React.ReactNode }) {
  return (
    <label className="inline-flex cursor-pointer items-start gap-2.5 text-sm text-text">
      <input type="checkbox" className={cn(tick, "mt-px")} {...rest} />
      <span>
        {label}
        {hint ? <span className="mt-0.5 block text-[13px] text-subtle">{hint}</span> : null}
      </span>
    </label>
  );
}

/**
 * A radio drawn as a tile: a title and one line saying what choosing it does. Group them
 * in a fieldset with the same name.
 */
export function OptionCard({
  title,
  description,
  className,
  ...rest
}: Omit<React.InputHTMLAttributes<HTMLInputElement>, "type" | "title"> & { title: React.ReactNode; description?: React.ReactNode }) {
  return (
    <label
      className={cn(
        "group flex cursor-pointer items-start gap-3 rounded-[var(--radius-panel)] bg-surface-2 px-4 py-3 ring-1 ring-transparent ring-inset transition-colors hover:bg-surface-3 has-[:checked]:bg-primary-soft has-[:checked]:ring-primary has-[:disabled]:cursor-not-allowed has-[:disabled]:opacity-50",
        className,
      )}
    >
      <input
        type="radio"
        className="mt-0.5 size-[18px] shrink-0 cursor-pointer appearance-none rounded-full bg-field ring-1 ring-border-strong ring-inset transition-shadow checked:ring-[6px] checked:ring-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
        {...rest}
      />
      <span className="min-w-0">
        <span className="block text-sm font-medium text-text">{title}</span>
        {description ? <span className="mt-0.5 block text-[13px] text-muted">{description}</span> : null}
      </span>
    </label>
  );
}

/** An on/off switch with its state written beside it. */
export function Switch({
  checked,
  onChange,
  label,
  disabled,
  id,
}: {
  checked: boolean;
  onChange: (next: boolean) => void;
  label?: React.ReactNode;
  disabled?: boolean;
  id?: string;
}) {
  return (
    <label className="inline-flex cursor-pointer items-center gap-3 text-sm text-text">
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={cn(
          "relative h-6 w-11 shrink-0 rounded-full transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:opacity-50",
          checked ? "bg-primary" : "bg-field ring-1 ring-border-strong ring-inset",
        )}
      >
        <span
          className={cn(
            "absolute top-1 left-1 size-4 rounded-full transition-transform",
            checked ? "translate-x-5 bg-on-primary" : "bg-subtle",
          )}
          aria-hidden
        />
      </button>
      {label}
    </label>
  );
}
