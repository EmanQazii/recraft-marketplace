import { Star } from "lucide-react";

export function Stars({ rating }: { rating: number }) {
  return (
    <span className="inline-flex items-center gap-0.5" aria-label={`${rating} of 5 stars`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <Star key={i} className={i <= rating ? "size-3.5 fill-warning-fill text-warning-fill" : "size-3.5 fill-surface-3 text-surface-3"} aria-hidden />
      ))}
    </span>
  );
}
