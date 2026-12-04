import { Bot, BrainCircuit, Building2, HeartPulse, Orbit, Sprout, Waves, Zap } from 'lucide-react'
import { getRoomTheme } from '../data/roomThemes.js'

const ICONS = {
  'room-health': HeartPulse,
  'room-minds': BrainCircuit,
  'room-daily': Bot,
  'room-planet': Sprout,
  'room-power': Zap,
  'room-cities': Building2,
  'room-cosmos': Orbit,
  'room-ocean': Waves,
}

// Le signe seul, sans le cercle qui l'entoure (utilisé pour les médaillons du hall).
export function RoomGlyph({ roomId, size = 22 }) {
  const Icon = ICONS[roomId] ?? Orbit
  return <Icon size={size} strokeWidth={1.4} aria-hidden="true" />
}

export default function RoomIcon({ roomId, size = 22, compact = false, className = '' }) {
  const Icon = ICONS[roomId] ?? Orbit
  return (
    <span
      className={`room-icon ${compact ? 'is-compact' : ''} ${className}`}
      style={{ '--room-color': getRoomTheme(roomId).couleur }}
      aria-hidden="true"
    >
      <Icon size={size} strokeWidth={1.5} />
    </span>
  )
}
