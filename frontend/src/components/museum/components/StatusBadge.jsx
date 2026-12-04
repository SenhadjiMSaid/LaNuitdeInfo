export const REALITY_STATUSES = {
  existing: { label: 'Réalité 2026', className: 'status-existing' },
  in_development: { label: 'En développement', className: 'status-development' },
  future_scenario: { label: 'Scénario imaginé', className: 'status-future' },
}

export default function StatusBadge({ status }) {
  const config = REALITY_STATUSES[status] ?? REALITY_STATUSES.future_scenario
  return <span className={`reality-badge ${config.className}`}>{config.label}</span>
}
