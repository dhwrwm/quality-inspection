import { cn } from "@/lib/utils";

const STATUSES = {
  accepted: { label: "Accepted", className: "bg-accepted text-accepted-foreground" },
  overridden: { label: "Overridden", className: "bg-overridden text-overridden-foreground" },
  manual: { label: "Manual", className: "bg-secondary text-secondary-foreground" },
};

export function StatusBadge({ wasOverridden }: { wasOverridden: boolean | null }) {
  const status = wasOverridden === null ? "manual" : wasOverridden ? "overridden" : "accepted";
  const { label, className } = STATUSES[status];
  return (
    <span className={cn("rounded-full px-2.5 py-1 text-sm font-semibold", className)}>{label}</span>
  );
}
