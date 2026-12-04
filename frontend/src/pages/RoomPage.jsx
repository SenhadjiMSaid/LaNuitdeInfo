import { motion } from 'framer-motion'
import { ArrowLeft, ArrowUpRight, Focus } from 'lucide-react'
import { Link, useParams } from 'react-router'
import AchievementImage from '../components/AchievementImage.jsx'
import RoomIcon from '../components/RoomIcon.jsx'
import StatusBadge from '../components/StatusBadge.jsx'
import StatusFilter from '../components/StatusFilter.jsx'
import NotFoundPage from './NotFoundPage.jsx'

export default function RoomPage({ data, simpleMode, statusFilter, onStatusFilterChange }) {
  const { id } = useParams()
  const room = data?.rooms.find((item) => item.id === id)
  if (!data) return <main id="contenu" />
  if (!room) return <NotFoundPage data={data} />

  const roomAchievements = data.achievements.filter((achievement) => achievement.room_id === id)
  const achievements = statusFilter === 'all'
    ? roomAchievements
    : roomAchievements.filter((achievement) => achievement.reality_status === statusFilter)

  return (
    <motion.main
      id="contenu"
      className={simpleMode ? 'simple-page room-simple' : 'room-interface'}
      initial={{ opacity: 0, scale: 0.99 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.985 }}
      transition={{ duration: 0.25 }}
      style={{ '--room-color': room.couleur }}
    >
      <section className="room-heading">
        <Link className="back-link" to="/"><ArrowLeft size={17} aria-hidden="true" /> Retour au hall</Link>
        <p className="eyebrow">Pavillon · {String(data.rooms.indexOf(room) + 1).padStart(2, '0')}</p>
        <div className="room-title-line"><RoomIcon roomId={room.id} size={28} /><h1>{room.name}</h1></div>
        <p>{room.description}</p>
        <StatusFilter value={statusFilter} onChange={onStatusFilterChange} id={`room-status-${room.id}`} />
        {!simpleMode && <span className="memory-instruction"><Focus size={16} aria-hidden="true" /> Survolez ou focalisez une carte pour raviver le souvenir.</span>}
      </section>

      {simpleMode ? (
        <section className="simple-section" aria-labelledby="memories-title">
          <div className="section-heading"><p className="eyebrow">{achievements.length} archives affichées sur {roomAchievements.length}</p><h2 id="memories-title">Cartes-souvenirs</h2></div>
          {achievements.length ? (
            <div className="memory-grid">
              {achievements.map((achievement) => (
                <Link className="memory-card simple-memory-card" to={`/expo/${achievement.id}`} key={achievement.id}>
                  <span className="memory-image-wrap">
                    <AchievementImage achievement={achievement} />
                    <StatusBadge status={achievement.reality_status} />
                  </span>
                  <span className="memory-content">
                    <span className="memory-year">{achievement.year}</span>
                    <strong>{achievement.title}</strong>
                    <span className="memory-open">Lire le souvenir <ArrowUpRight size={17} aria-hidden="true" /></span>
                  </span>
                </Link>
              ))}
            </div>
          ) : <p className="empty-filter">Aucune réussite de cette salle ne correspond à ce statut.</p>}
        </section>
      ) : (
        <nav className="memory-index glass-panel" aria-label="Accès clavier aux cartes-souvenirs">
          <p className="eyebrow">Archives de la salle <span>{achievements.length} / {roomAchievements.length}</span></p>
          <div>
            {achievements.map((achievement) => (
              <Link to={`/expo/${achievement.id}`} key={achievement.id}>
                <span>{achievement.year}</span><strong>{achievement.title}</strong><ArrowUpRight size={15} aria-hidden="true" />
              </Link>
            ))}
          </div>
          {!achievements.length && <p className="empty-filter">Aucune archive pour ce filtre.</p>}
        </nav>
      )}
    </motion.main>
  )
}
