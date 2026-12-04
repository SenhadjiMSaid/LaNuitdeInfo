import { useEffect, useRef } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import { ArrowLeft, ArrowRight, ExternalLink, Quote } from 'lucide-react'
import { Link, useNavigate, useParams } from '@tanstack/react-router'
import AchievementImage from '../components/AchievementImage.jsx'
import RoomIcon from '../components/RoomIcon.jsx'
import StatusBadge from '../components/StatusBadge.jsx'
import NotFoundPage from './NotFoundPage.jsx'

function sourceLabel(source, index) {
  try {
    return `Source ${index + 1} · ${new URL(source).hostname.replace(/^www\./, '')}`
  } catch {
    return `Source ${index + 1}`
  }
}

// Retire le préfixe « Récit fictif depuis 2046 : » / « Regard imaginé depuis 2046 : »
// et les guillemets : la citation affiche déjà sa provenance en dessous.
function perspectiveQuote(text = '') {
  return text
    .replace(/^[^:«]*depuis \d{4}\s*:\s*/, '')
    .replace(/^«\s*/, '')
    .replace(/\s*»$/, '')
}

export default function ExpoPage({ data, simpleMode }) {
  const { id } = useParams({ strict: false })
  const navigate = useNavigate()
  const titleRef = useRef(null)
  const reducedMotion = useReducedMotion()
  const achievement = data?.achievements.find((item) => item.id === id)
  const roomAchievements = achievement
    ? data.achievements.filter((item) => item.room_id === achievement.room_id)
    : []
  const index = roomAchievements.findIndex((item) => item.id === id)
  const previous = roomAchievements[(index - 1 + roomAchievements.length) % roomAchievements.length]
  const next = roomAchievements[(index + 1) % roomAchievements.length]

  useEffect(() => {
    if (!achievement) return
    titleRef.current?.focus({ preventScroll: true })
    document.querySelector('.museum-shell.is-expo')?.scrollTo({ top: 0, behavior: 'instant' })
    const onKeyDown = (event) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        navigate({ to: '/salle/$id', params: { id: achievement.room_id } })
        return
      }
      if (event.altKey && event.key === 'ArrowLeft') {
        event.preventDefault()
        navigate({ to: '/expo/$id', params: { id: previous.id } })
        return
      }
      if (event.altKey && event.key === 'ArrowRight') {
        event.preventDefault()
        navigate({ to: '/expo/$id', params: { id: next.id } })
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [achievement, navigate, previous, next])

  if (!data) return <main id="contenu" />
  if (!achievement) return <NotFoundPage data={data} />

  const room = data.rooms.find((item) => item.id === achievement.room_id)
  const domain = data.domains.find((item) => item.id === achievement.domain)
  const details = [
    ['Problème', achievement.problem],
    ['Solution', achievement.solution],
    ['Description', achievement.description],
    ['Impact', achievement.impact],
  ]

  return (
    <motion.main
      id="contenu"
      className={`expo-route ${simpleMode ? 'expo-simple' : ''}`}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: reducedMotion ? 0 : 0.2 }}
      style={{ '--room-color': room.couleur }}
    >
      <article className="expo-full" aria-labelledby="expo-title">
        <header className="expo-hero">
          <AchievementImage achievement={achievement} loading="eager" className="expo-hero-image" />
          <div className="expo-hero-shade" aria-hidden="true" />
          <Link className="back-link expo-back" to="/salle/$id" params={{ id: room.id }}>
            <ArrowLeft size={17} aria-hidden="true" /> Retour à la salle
          </Link>
          <div className="expo-hero-content">
            <Link className="expo-room-link" to="/salle/$id" params={{ id: room.id }}><RoomIcon roomId={room.id} size={20} compact />{room.name}</Link>
            <p className="expo-hero-year">{achievement.year}</p>
            <h1 id="expo-title" ref={titleRef} tabIndex={-1}>{achievement.title}</h1>
            <div className="expo-hero-meta">
              <StatusBadge status={achievement.reality_status} />
              {achievement.tags.map((tag) => <span className="expo-tag" key={tag}>#{tag}</span>)}
            </div>
          </div>
        </header>

        <div className="expo-content">
          <div className="expo-main-column">
            {details.map(([heading, text]) => (
              <section key={heading} aria-labelledby={`expo-${heading.toLowerCase()}`}>
                <h2 id={`expo-${heading.toLowerCase()}`}>{heading}</h2>
                <p>{text}</p>
              </section>
            ))}
          </div>

          <aside className="expo-facts" aria-label="Informations sur la réussite">
            <dl>
              <div><dt>Année</dt><dd>{achievement.year}</dd></div>
              <div><dt>Domaine</dt><dd>{domain?.name ?? achievement.domain}</dd></div>
              <div><dt>Salle</dt><dd><Link to="/salle/$id" params={{ id: room.id }}>{room.name}</Link></dd></div>
            </dl>
            <section>
              <h2>Dans le monde réel</h2>
              <p>{achievement.real_world_inspiration}</p>
            </section>
            {achievement.sources?.length > 0 && <section>
              <h2>Sources</h2>
              <ul className="expo-sources">
                {achievement.sources.map((source, sourceIndex) => (
                  <li key={source}>
                    <a href={source} target="_blank" rel="noopener">
                      {sourceLabel(source, sourceIndex)}<ExternalLink size={15} aria-hidden="true" />
                    </a>
                  </li>
                ))}
              </ul>
            </section>}
          </aside>
        </div>

        <blockquote className="expo-perspective">
          <Quote size={24} strokeWidth={1.5} aria-hidden="true" />
          <p>{perspectiveQuote(achievement.historical_perspective)}</p>
          <cite>Regard imaginé depuis {data.museum.perspective_year}</cite>
        </blockquote>

        {achievement.reality_status !== 'existing' && (
          <p className="expo-disclaimer">{data.museum.disclaimer}</p>
        )}

        <nav className="expo-navigation" aria-label="Parcourir les réussites de la salle">
          <Link className="expo-nav-card" to="/expo/$id" params={{ id: previous.id }}>
            <AchievementImage achievement={previous} decorative />
            <span><small><ArrowLeft size={16} aria-hidden="true" /> Précédente</small><strong>{previous.title}</strong><em>{previous.year}</em></span>
          </Link>
          <Link className="expo-nav-card is-next" to="/expo/$id" params={{ id: next.id }}>
            <AchievementImage achievement={next} decorative />
            <span><small>Suivante <ArrowRight size={16} aria-hidden="true" /></small><strong>{next.title}</strong><em>{next.year}</em></span>
          </Link>
        </nav>
      </article>
    </motion.main>
  )
}
