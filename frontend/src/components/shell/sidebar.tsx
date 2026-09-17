"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, HeartPulse } from "lucide-react";

import { isNavItemActive, NAV_ITEMS } from "@/components/shell/nav-items";
import { cn } from "@/lib/utils";

export function Sidebar({
  open,
  onNavigate,
}: {
  /** Controls the slide-in drawer below `lg`; above it the rail is always shown. */
  open: boolean;
  onNavigate: () => void;
}) {
  const pathname = usePathname();

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-30 bg-black/30 lg:hidden"
          onClick={onNavigate}
          aria-hidden
        />
      )}

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r bg-sidebar transition-transform duration-200 lg:static lg:translate-x-0",
          open ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <Link
          href="/casepapers"
          onClick={onNavigate}
          className="flex items-center gap-2.5 px-5 py-4"
        >
          <span className="flex size-9 items-center justify-center rounded-xl bg-primary text-primary-foreground">
            <HeartPulse className="size-5" />
          </span>
          <span className="leading-tight">
            <span className="block font-semibold text-primary-strong">Clinical Teal</span>
            <span className="block text-[11px] text-muted-foreground">
              Care Records. Always With You.
            </span>
          </span>
        </Link>

        <nav className="thin-scroll flex-1 overflow-y-auto px-3 py-2">
          <ul className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const active = isNavItemActive(item, pathname);
              const Icon = item.icon;

              if (item.planned) {
                return (
                  <li key={item.label}>
                    <span
                      aria-disabled
                      title="Not built yet"
                      className="flex cursor-not-allowed items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-muted-foreground/55"
                    >
                      <Icon className="size-[18px] shrink-0" />
                      {item.label}
                    </span>
                  </li>
                );
              }

              return (
                <li key={item.label}>
                  <Link
                    href={item.href}
                    onClick={onNavigate}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors",
                      active
                        ? "bg-primary font-medium text-primary-foreground shadow-sm"
                        : "text-sidebar-foreground hover:bg-sidebar-accent",
                    )}
                  >
                    <Icon className="size-[18px] shrink-0" />
                    {item.label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="m-3 rounded-xl bg-primary-soft p-4">
          <Activity className="size-5 text-primary-strong" />
          <p className="mt-2 text-sm font-semibold leading-snug text-primary-strong">
            Better Records
            <br />
            Better Care
          </p>
        </div>
      </aside>
    </>
  );
}
