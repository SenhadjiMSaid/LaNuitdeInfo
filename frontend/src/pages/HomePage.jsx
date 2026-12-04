import { useState } from 'react'
import { motion } from 'framer-motion'
import { ArrowUpRight, MousePointer2 } from 'lucide-react'
import { Link } from 'react-router'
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

export default function HomePage({ data, simpleMode, statusFilter, onStatusFilterChange }) {
  const [selectedYear, setSelectedYear] = useState(null)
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
                <Link className="room-card" to={`/salle/${room.id}`} key={room.id} style={{ '--room-color': room.couleur }}>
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
    <motion.main id="contenu" className="hall-interface" {...pageMotion}>
      <section className="hall-heading" aria-labelledby="hall-title">
        <p className="eyebrow">Le hall · Cœur de mémoire</p>
        <h1 id="hall-title">Que voulez-vous<br /><em>ne pas oublier ?</em></h1>
        <p>{data.museum.description}</p>
        <div className="gesture-hint"><MousePointer2 size={16} aria-hidden="true" /> Glissez pour observer · Sélectionnez pour entrer</div>
        <p className="museum-disclaimer hall-disclaimer">{data.museum.disclaimer}</p>
      </section>

      <nav className="pavilion-index glass-panel" aria-label={`Accès direct aux ${data.rooms.length} salles`}>
        <p className="eyebrow">Pavillons <span>{String(data.rooms.length).padStart(2, '0')}</span></p>
        <ol>
          {data.rooms.map((room, index) => (
            <li key={room.id}>
              <Link to={`/salle/${room.id}`} style={{ '--room-color': room.couleur }}>
                <span className="pavilion-number">{String(index + 1).padStart(2, '0')}</span>
                <RoomIcon roomId={room.id} size={17} compact />
                <strong>{room.name}</strong><ArrowUpRight className="pavilion-arrow" size={16} aria-hidden="true" />
              </Link>
            </li>
          ))}
        </ol>
      </nav>

      {yearPanel}
      {timeline}
    </motion.main>
  )
}
