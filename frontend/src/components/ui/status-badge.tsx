import { cn } from "@/lib/utils";
import type { FormStatus } from "@/lib/api";

/**
 * The ledger's status pill.
 *
 * The system stores three statuses; these are their front-desk names. "Completed"
 * is what staff call a submitted casepaper, so the label follows the clinic, not
 * the enum - but nothing is renamed in the database, where `submitted` still
 * means "validated and locked".
 */
const STATUS_STYLE: Record<FormStatus, { label: string; className: string }> = {
  draft: {
    label: "Draft",
    className: "bg-[var(--status-draft-bg)] text-[var(--status-draft-fg)]",
  },
  submitted: {
    label: "Completed",
    className: "bg-[var(--status-done-bg)] text-[var(--status-done-fg)]",
  },
  amended: {
    label: "Amended",
    className: "bg-[var(--status-signed-bg)] text-[var(--status-signed-fg)]",
  },
};

export function StatusBadge({
  status,
  className,
}: {
  status: FormStatus;
  className?: string;
}) {
  const style = STATUS_STYLE[status] ?? {
    label: status,
    className: "bg-[var(--status-archived-bg)] text-[var(--status-archived-fg)]",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md px-2.5 py-1 text-xs font-medium",
        style.className,
        className,
      )}
    >
      {style.label}
    </span>
  );
}

export function statusLabel(status: FormStatus): string {
  return STATUS_STYLE[status]?.label ?? status;
}
