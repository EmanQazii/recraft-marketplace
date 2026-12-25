import { Globe2, Users } from "lucide-react";

import { Badge } from "@/components/ui/badge";

/** Public job (posted to the board) or invited craftsmen. */
export function VisibilityBadge({ visibility }: { visibility: string }) {
  return visibility === "open" ? (
    <Badge tone="accent" className="inline-flex items-center gap-1"><Globe2 className="size-3" /> Public job</Badge>
  ) : (
    <Badge tone="muted" className="inline-flex items-center gap-1"><Users className="size-3" /> Invited</Badge>
  );
}
