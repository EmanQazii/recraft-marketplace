import { ChevronLeft } from "lucide-react";
import Link from "next/link";

export function PageHeader({
  title,
  description,
  actions,
  back,
  meta,
}: {
  title: React.ReactNode;
  description?: React.ReactNode;
  actions?: React.ReactNode;
  back?: { href: string; label: string };
  meta?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-4 sm:mb-8 lg:flex-row lg:items-end lg:justify-between">
      <div className="min-w-0">
        {back ? (
          <Link href={back.href} className="-ml-1 mb-3 inline-flex items-center gap-1 rounded-full py-1 pr-3 pl-1 text-sm text-ink-muted transition-colors hover:bg-ink-line hover:text-ink">
            <ChevronLeft className="size-4" /> {back.label}
          </Link>
        ) : null}
        <h1 className="font-display text-[26px] leading-tight text-ink sm:text-[34px]">{title}</h1>
        {description ? <p className="mt-2 max-w-2xl text-[15px] leading-relaxed text-ink-muted">{description}</p> : null}
        {meta ? <div className="mt-3 flex flex-wrap items-center gap-2 text-ink-muted">{meta}</div> : null}
      </div>
      {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
    </div>
  );
}
