import type { LucideIcon } from "lucide-react";
import {
  CalendarDays,
  FileText,
  FilePlus2,
  Images,
  LayoutDashboard,
  Settings,
  Stethoscope,
  UserRound,
  Users,
  UsersRound,
} from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
  /** Screens not built yet render greyed out rather than leading to a dead end. */
  planned?: boolean;
  /** Also highlight this item for nested routes under these prefixes. */
  matches?: string[];
}

export const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Patients", href: "/patients", icon: Users, matches: ["/patients/"] },
  {
    label: "Casepaper Ledger",
    href: "/casepapers",
    icon: FileText,
    matches: ["/forms/"],
  },
  { label: "New Casepaper", href: "/patients/new", icon: FilePlus2 },
  { label: "Appointments", href: "/appointments", icon: CalendarDays, planned: true },
  { label: "Forms & Templates", href: "/forms-templates", icon: FileText },
  { label: "Media Library", href: "/media-library", icon: Images },
  { label: "Reports", href: "/reports", icon: Stethoscope, planned: true },
  { label: "Doctors", href: "/doctors", icon: UserRound, planned: true },
  { label: "Staff", href: "/staff", icon: UsersRound, planned: true },
  { label: "Settings", href: "/settings", icon: Settings, planned: true },
];

export function isNavItemActive(item: NavItem, pathname: string): boolean {
  if (pathname === item.href) return true;
  // "New Casepaper" and "Patients" both start with /patients - only exact match
  // may claim /patients/new, so check the more specific item first.
  if (item.href === "/patients") return pathname.startsWith("/patients/") && pathname !== "/patients/new";
  return (item.matches ?? []).some((prefix) => pathname.startsWith(prefix));
}
