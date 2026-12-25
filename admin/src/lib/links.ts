/** Admin pages for the things other records point at (report targets, chat contexts, log rows). */
export function adminHref(type: string, id: number | null | undefined): string | null {
  if (!id) return null;
  const map: Record<string, string> = {
    listing: `/listings/${id}`,
    product: `/products/${id}`,
    portfolio_item: `/portfolio/${id}`,
    template: `/templates/${id}`,
    user: `/users/${id}`,
    craftsman: `/approvals/craftsman/${id}`,
    seller_profile: `/approvals/seller/${id}`,
    craftsman_profile: `/approvals/craftsman/${id}`,
    dispute: `/disputes/${id}`,
    order: `/orders/${id}`,
    request: `/requests/${id}`,
    transport: `/transport/${id}`,
    review: `/reviews/${id}`,
    report: `/reports/${id}`,
    job: `/jobs/${id}`,
  };
  return map[type] ?? null;
}
