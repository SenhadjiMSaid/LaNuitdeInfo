import { useEffect, useState } from 'react'
import RoomIcon from './RoomIcon.jsx'

export default function AchievementImage({
  achievement,
  decorative = false,
  loading = 'lazy',
  className = '',
}) {
  const [failed, setFailed] = useState(false)
  const source = achievement?.image ?? ''

  useEffect(() => setFailed(false), [source])

  if (!source || failed) {
    return (
      <span className={`achievement-fallback ${className}`} aria-hidden="true">
        <RoomIcon roomId={achievement.room_id} size={42} />
        <strong>{achievement.title}</strong>
      </span>
    )
  }

  return (
    <img
      className={className}
      src={source}
      alt={decorative ? '' : achievement.image_alt}
      width="1600"
      height="1000"
      loading={loading}
      draggable="false"
      onError={() => setFailed(true)}
    />
  )
}
