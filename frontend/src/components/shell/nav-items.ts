import type { LucideIcon } from "lucide-react";
import {
  CalendarDays,
  FileText,
  FilePlus2,
  Images,
  LayoutDashboard,
  Pill,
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
  // Every form belongs to a patient, so a filled form highlights Patients.
  // (The Casepaper Ledger is hidden for now; its page lives in app/(app)/_casepapers.)
  { label: "Patients", href: "/patients", icon: Users, matches: ["/patients/", "/forms/"] },
  { label: "New Casepaper", href: "/patients/new", icon: FilePlus2 },
  { label: "Appointments", href: "/appointments", icon: CalendarDays, planned: true },
  { label: "Forms & Templates", href: "/forms-templates", icon: FileText },
  // The list the OPD/IPD prescription columns suggest from.
  { label: "Medicines", href: "/medicines", icon: Pill },
  { label: "Media Library", href: "/media-library", icon: Images },
  { label: "Reports", href: "/reports", icon: Stethoscope, planned: true },
  { label: "Doctors", href: "/doctors", icon: UserRound, planned: true },
  { label: "Staff", href: "/staff", icon: UsersRound, planned: true },
  { label: "Settings", href: "/settings", icon: Settings, planned: true },
];

export function isNavItemActive(item: NavItem, pathname: string): boolean {
  if (pathname === item.href) return true;
  // /patients/new also starts with "/patients/" - only "New Casepaper" (matched
  // exactly above) may claim it, not Patients.
  if (pathname === "/patients/new") return false;
  return (item.matches ?? []).some((prefix) => pathname.startsWith(prefix));
}
