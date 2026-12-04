import { Button } from '@/components/ui/button'
import { useRef } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import { RotateCcw } from 'lucide-react'
import StatusFilter from './StatusFilter.jsx'

export default function Timeline({
  achievements,
  rooms,
  museum,
  selectedYear,
  onSelect,
  statusFilter,
  onStatusFilterChange,
}) {
  const reducedMotion = useReducedMotion()
  const buttonRefs = useRef([])
  const years = Array.from(
    { length: museum.end_year - museum.start_year + 1 },
    (_, index) => museum.start_year + index,
  )
  const majorYears = new Set([2026, 2030, 2035, 2040, 2046])
  const visibleAchievements = statusFilter === 'all'
    ? achievements
    : achievements.filter((achievement) => achievement.reality_status === statusFilter)

  function moveFocus(event, index) {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return
    event.preventDefault()
    const direction = event.key === 'ArrowLeft' ? -1 : 1
    const nextIndex = event.key === 'Home'
      ? 0
      : event.key === 'End'
        ? years.length - 1
        : (index + direction + years.length) % years.length
    buttonRefs.current[nextIndex]?.focus()
  }

  return (
    <section className="timeline" aria-labelledby="timeline-title">
      <div className="timeline-heading">
        <div className="timeline-title-group">
          <p className="eyebrow">Frise du temps</p>
          <h2 id="timeline-title">{museum.start_year} <span>→</span> {museum.end_year}</h2>
        </div>
        <StatusFilter value={statusFilter} onChange={onStatusFilterChange} id="timeline-status-filter" />
        {selectedYear && (
          <Button variant="ghost" type="button" className="icon-button timeline-reset" onClick={() => onSelect(null)} aria-label="Fermer le panneau de l’année">
            <RotateCcw size={17} aria-hidden="true" />
          </Button>
        )}
      </div>
      <div className="timeline-track-wrap">
        <div
          className="timeline-track"
          role="group"
          aria-label="Choisir une année. Utilisez les flèches gauche et droite, puis Entrée pour ouvrir."
        >
          {years.map((year, index) => {
            const matches = visibleAchievements.filter((achievement) => achievement.year === year)
            const roomIds = [...new Set(matches.map((achievement) => achievement.room_id))]
            const firstRoomColor = rooms.find((room) => room.id === matches[0]?.room_id)?.couleur ?? 'var(--museum-room-ocean)'
            const tooltipId = `year-tooltip-${year}`
            const label = `${year}, ${matches.length} réussite${matches.length > 1 ? 's' : ''}. Entrée pour ${selectedYear === year ? 'fermer' : 'ouvrir'}.`
            return (
              <Button variant="ghost"
                key={year}
                ref={(node) => { buttonRefs.current[index] = node }}
                type="button"
                data-year={year}
                className={`year-point ${majorYears.has(year) ? 'is-major' : ''}`}
                style={{ '--year-color': firstRoomColor, '--dot-size': `${7 + Math.min(matches.length, 7) * 1.05}px` }}
                aria-pressed={selectedYear === year}
                aria-label={label}
                aria-describedby={tooltipId}
                onClick={() => onSelect(selectedYear === year ? null : year)}
                onKeyDown={(event) => {
                  if (event.key === 'Escape' && selectedYear) {
                    event.preventDefault()
                    onSelect(null)
                  }
                  moveFocus(event, index)
                }}
              >
                {selectedYear === year && (
                  <motion.span
                    className="year-selected-halo"
                    layoutId="selected-year-halo"
                    aria-hidden="true"
                    transition={{ duration: reducedMotion ? 0 : 0.22, ease: 'easeOut' }}
                  />
                )}
                <span className="year-dot" aria-hidden="true" />
                <span className="year-segments" aria-hidden="true">
                  {roomIds.map((roomId) => {
                    const room = rooms.find((item) => item.id === roomId)
                    return <i key={roomId} style={{ '--segment-color': room?.couleur }} />
                  })}
                </span>
                <span className="year-label">{year}</span>
                <span className="year-tooltip" id={tooltipId} role="tooltip">
                  <strong>{year} · {matches.length} réussite{matches.length > 1 ? 's' : ''}</strong>
                  {matches.length ? (
                    <span>{matches.slice(0, 3).map((achievement) => achievement.title).join(' · ')}</span>
                  ) : <span>Aucune réussite pour ce filtre.</span>}
                </span>
              </Button>
            )
          })}
        </div>
      </div>
    </section>
  )
}
