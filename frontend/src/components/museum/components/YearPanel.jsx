import { Button } from '@/components/ui/button'
import { useEffect } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { ArrowUpRight, X } from 'lucide-react'
import { Link } from '@tanstack/react-router'
import AchievementImage from './AchievementImage.jsx'
import StatusBadge from './StatusBadge.jsx'

export default function YearPanel({ year, achievements, onClose }) {
  const reducedMotion = useReducedMotion()
  const matches = achievements.filter((achievement) => achievement.year === year)

  useEffect(() => {
    if (!year) return undefined
    const closeOnEscape = (event) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        onClose()
      }
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [year, onClose])

  return (
    <AnimatePresence>
      {year && (
        <motion.section
          key={year}
          className="year-panel glass-panel"
          aria-labelledby="year-panel-title"
          aria-live="polite"
          initial={reducedMotion ? { opacity: 0 } : { opacity: 0, y: 14, scale: 0.98 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={reducedMotion ? { opacity: 0 } : { opacity: 0, y: 8, scale: 0.98 }}
          transition={{ duration: reducedMotion ? 0 : 0.24 }}
        >
          <div className="year-panel-heading">
            <div>
              <p className="eyebrow">{matches.length ? `${matches.length} souvenir${matches.length > 1 ? 's' : ''} retrouvé${matches.length > 1 ? 's' : ''}` : 'Aucun souvenir pour ce filtre'}</p>
              <h2 id="year-panel-title">{year}</h2>
            </div>
            <Button variant="ghost" className="icon-button" type="button" onClick={onClose} aria-label="Fermer le panneau de cette année">
              <X size={19} aria-hidden="true" />
            </Button>
          </div>
          {matches.length ? (
            <div className="year-results">
              {matches.map((achievement) => (
                <Link className="year-result" to="/expo/$id" params={{ id: achievement.id }} key={achievement.id}>
                  <span className="year-result-image"><AchievementImage achievement={achievement} decorative loading="eager" /></span>
                  <span className="year-result-copy">
                    <strong>{achievement.title}</strong>
                    <StatusBadge status={achievement.reality_status} />
                  </span>
                  <ArrowUpRight size={18} aria-hidden="true" />
                </Link>
              ))}
            </div>
          ) : <p className="empty-filter">Essayez un autre statut ou choisissez une autre année.</p>}
        </motion.section>
      )}
    </AnimatePresence>
  )
}
