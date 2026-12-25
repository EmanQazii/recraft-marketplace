import { Card } from "./card";
import { Pagination } from "./pagination";

/** A queue: filters, the table (or cards on phones) and paging, in one card. */
export function ListCard({
  filters,
  children,
  page,
}: {
  filters?: React.ReactNode;
  children: React.ReactNode;
  page?: { total: number; limit: number; offset: number; onChange: (offset: number) => void };
}) {
  return (
    <Card className="overflow-hidden">
      {filters}
      {children}
      {page ? <Pagination {...page} /> : null}
    </Card>
  );
}
