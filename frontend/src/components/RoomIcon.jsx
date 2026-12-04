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
