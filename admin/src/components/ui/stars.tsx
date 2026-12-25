import { Star } from "lucide-react";

export function Stars({ rating }: { rating: number }) {
  return (
    <span className="inline-flex items-center gap-0.5" aria-label={`${rating} of 5 stars`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <Star key={i} className={i <= rating ? "size-3.5 fill-warning text-warning" : "size-3.5 text-border-strong"} aria-hidden />
      ))}
    </span>
  );
}
