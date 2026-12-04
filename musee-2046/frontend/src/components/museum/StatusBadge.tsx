import { REALITY_STATUSES, type RealityStatus } from "@/data/museum";

export function StatusBadge({ status }: { status: RealityStatus }) {
  const config = REALITY_STATUSES[status];
  return <span className={`reality-badge ${config.className}`}>{config.label}</span>;
}
