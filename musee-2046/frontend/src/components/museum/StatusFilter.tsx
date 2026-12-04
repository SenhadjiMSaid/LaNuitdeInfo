import {
  REALITY_STATUSES,
  parseStatus,
  type RealityStatus,
  type StatusFilterValue,
} from "@/data/museum";

export function StatusFilter({
  value,
  onChange,
  id = "status-filter",
}: {
  value: StatusFilterValue;
  onChange: (value: StatusFilterValue) => void;
  id?: string;
}) {
  return (
    <label className="status-filter" htmlFor={id}>
      <span>Filtrer par réalité</span>
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(parseStatus(event.target.value) ?? "all")}
      >
        <option value="all">Tous les statuts</option>
        {(Object.keys(REALITY_STATUSES) as RealityStatus[]).map((status) => (
          <option value={status} key={status}>
            {REALITY_STATUSES[status].label}
          </option>
        ))}
      </select>
    </label>
  );
}
