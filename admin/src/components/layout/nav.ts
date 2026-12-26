import {
  Activity,
  BadgeCheck,
  BarChart3,
  Boxes,
  Briefcase,
  ClipboardList,
  Flag,
  Gavel,
  Hammer,
  Images,
  LayoutDashboard,
  Link2,
  MessagesSquare,
  Package,
  Settings,
  ShoppingCart,
  Star,
  Tags,
  Truck,
  Users,
  type LucideIcon,
} from "lucide-react";

import type { Overview } from "@/lib/api/types";

export type NavItem = {
  href: string;
  label: string;
  icon: LucideIcon;
  /** The queue count shown as a badge, from GET /admin/overview. */
  count?: (o: Overview) => number;
};
export type NavGroup = { label: string; items: NavItem[] };

export const NAV: NavGroup[] = [
  {
    label: "Overview",
    items: [
      { href: "/", label: "Dashboard", icon: LayoutDashboard },
      { href: "/analytics", label: "Analytics", icon: BarChart3 },
    ],
  },
  {
    label: "Approvals",
    items: [
      { href: "/approvals", label: "Provider approvals", icon: BadgeCheck, count: (o) => o.queues.seller_approvals + o.queues.craftsman_approvals },
      { href: "/portfolio", label: "Portfolio", icon: Images, count: (o) => o.queues.portfolio_items },
    ],
  },
  {
    label: "Content",
    items: [
      { href: "/listings", label: "Material listings", icon: Boxes, count: (o) => o.queues.listings },
      { href: "/products", label: "Products", icon: Package, count: (o) => o.queues.products },
      { href: "/templates", label: "Project templates", icon: Hammer },
      { href: "/price-baselines", label: "Price baselines", icon: Tags },
      { href: "/listing-links", label: "Listing links", icon: Link2 },
    ],
  },
  {
    label: "Operations",
    items: [
      { href: "/orders", label: "Orders", icon: ShoppingCart },
      { href: "/requests", label: "Project requests", icon: ClipboardList },
      { href: "/jobs", label: "Jobs", icon: Briefcase },
      { href: "/disputes", label: "Disputes", icon: Gavel, count: (o) => o.queues.disputes },
      { href: "/transport", label: "Transport", icon: Truck, count: (o) => o.queues.transport },
    ],
  },
  {
    label: "Community",
    items: [
      { href: "/users", label: "Users", icon: Users },
      { href: "/reviews", label: "Reviews", icon: Star },
      { href: "/reports", label: "User reports", icon: Flag, count: (o) => o.queues.reports },
      { href: "/conversations", label: "Conversations", icon: MessagesSquare },
    ],
  },
  {
    label: "System",
    items: [
      { href: "/settings", label: "Platform settings", icon: Settings },
      { href: "/activity", label: "Activity log", icon: Activity },
    ],
  },
];

export function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
}

export function titleFor(pathname: string): string {
  for (const g of NAV) for (const i of g.items) if (isActive(pathname, i.href)) return i.label;
  return "Admin";
}
