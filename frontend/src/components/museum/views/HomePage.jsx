import { Button } from '@/components/ui/button'
import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { ArrowUpRight, MousePointer2, RotateCcw, ZoomIn, ZoomOut } from 'lucide-react'
import { Link } from '@tanstack/react-router'
import AchievementImage from '../components/AchievementImage.jsx'
import RoomIcon from '../components/RoomIcon.jsx'
import Timeline from '../components/Timeline.jsx'
import YearPanel from '../components/YearPanel.jsx'

const pageMotion = {
  initial: { opacity: 0, scale: 0.99 },
  animate: { opacity: 1, scale: 1 },
  exit: { opacity: 0, scale: 0.99 },
  transition: { duration: 0.24 },
}

// Demande à la scène 3D du hall de rapprocher (< 1) ou d'éloigner (> 1) la caméra.
const zoom = (detail) => window.dispatchEvent(new CustomEvent('musee-zoom', { detail }))

export default function HomePage({ data, simpleMode, statusFilter, onStatusFilterChange }) {
  const [selectedYear, setSelectedYear] = useState(null)
  const [zoomed, setZoomed] = useState(false)
  useEffect(() => {
    const onZoomed = (event) => setZoomed(event.detail)
    window.addEventListener('musee-zoomed', onZoomed)
    return () => window.removeEventListener('musee-zoomed', onZoomed)
  }, [])
  if (!data) return <main id="contenu" />

  const filteredAchievements = statusFilter === 'all'
    ? data.achievements
    : data.achievements.filter((achievement) => achievement.reality_status === statusFilter)
  const roomCountLabel = `${data.rooms.length} salles. ${data.achievements.length} réussites.`

  const timeline = (
    <Timeline
      achievements={data.achievements}
      rooms={data.rooms}
      museum={data.museum}
      selectedYear={selectedYear}
      onSelect={setSelectedYear}
      statusFilter={statusFilter}
      onStatusFilterChange={onStatusFilterChange}
    />
  )
  const yearPanel = (
    <YearPanel year={selectedYear} achievements={filteredAchievements} onClose={() => setSelectedYear(null)} />
  )

  if (simpleMode) {
    return (
      <motion.main id="contenu" className="simple-page simple-home" {...pageMotion}>
        <section className="simple-hero">
          <p className="eyebrow">Archive orbitale · Fiction spéculative</p>
          <h1>{data.museum.name}</h1>
          <p className="simple-recit">{data.museum.description}</p>
          <p className="section-note">{roomCountLabel} Des souvenirs à rendre lisibles avant qu’ils ne disparaissent.</p>
          <p className="museum-disclaimer">{data.museum.disclaimer}</p>
        </section>
        <section className="simple-section" aria-labelledby="rooms-title">
          <div className="section-heading"><p className="eyebrow">Le hall</p><h2 id="rooms-title">Choisir une salle</h2></div>
          <div className="room-grid">
            {data.rooms.map((room, index) => {
              const firstAchievement = data.achievements.find((achievement) => achievement.room_id === room.id)
              return (
                <Link className="room-card" to="/salle/$id" params={{ id: room.id }} key={room.id} style={{ '--room-color': room.couleur }}>
                  <span className="room-number">Pavillon {String(index + 1).padStart(2, '0')}</span>
                  <RoomIcon roomId={room.id} size={26} className="room-shape" />
                  <span className="room-thumbnail">
                    <AchievementImage achievement={{ ...firstAchievement, room_id: room.id }} decorative />
                  </span>
                  <h3>{room.name}</h3>
                  <p>{room.description}</p>
                  <span className="room-link">Ouvrir la salle <ArrowUpRight size={18} aria-hidden="true" /></span>
                </Link>
              )
            })}
          </div>
        </section>
        {yearPanel}
        {timeline}
      </motion.main>
    )
  }

  return (
    <motion.main id="contenu" className={`hall-interface ${zoomed ? 'is-zoomed' : ''}`} {...pageMotion}>
      <section className="hall-heading" aria-labelledby="hall-title">
        <p className="eyebrow">Le hall · Cœur de mémoire</p>
        <h1 id="hall-title">Que voulez-vous<br /><em>ne pas oublier ?</em></h1>
        <p>{data.museum.description}</p>
        <p className="museum-disclaimer hall-disclaimer">{data.museum.disclaimer}</p>
      </section>

      {yearPanel}
      {timeline}
      <div className="zoom-controls glass-panel" role="group" aria-label="Zoom sur le hall">
        <Button variant="ghost" className="icon-button" type="button" onClick={() => zoom(0.8)} aria-label="Zoomer" title="Zoomer"><ZoomIn size={18} aria-hidden="true" /></Button>
        <Button variant="ghost" className="icon-button" type="button" onClick={() => zoom(1.25)} aria-label="Dézoomer" title="Dézoomer"><ZoomOut size={18} aria-hidden="true" /></Button>
        <Button variant="ghost" className="icon-button" type="button" onClick={() => zoom('reset')} aria-label="Revenir à la vue d’ensemble" title="Vue d’ensemble"><RotateCcw size={17} aria-hidden="true" /></Button>
      </div>
    </motion.main>
  )
}
