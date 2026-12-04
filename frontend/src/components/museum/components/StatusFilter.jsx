import { REALITY_STATUSES } from './StatusBadge.jsx'

export default function StatusFilter({ value, onChange, id = 'status-filter' }) {
  return (
    <label className="status-filter" htmlFor={id}>
      <span>Filtrer par réalité</span>
      <select id={id} value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="all">Tous les statuts</option>
        {Object.entries(REALITY_STATUSES).map(([status, config]) => (
          <option value={status} key={status}>{config.label}</option>
        ))}
      </select>
    </label>
  )
}
