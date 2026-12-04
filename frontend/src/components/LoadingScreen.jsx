import { RotateCcw } from 'lucide-react'

export default function LoadingScreen({ error, onRetry }) {
  return (
    <div className="loading-screen" role={error ? 'alert' : 'status'} aria-live="polite">
      <div className="loader-orbit" aria-hidden="true"><span /></div>
      <p className="eyebrow">Connexion à l’archive</p>
      <h1>{error ? 'Le souvenir reste hors de portée.' : 'Ouverture des souvenirs'}</h1>
      <p>{error || 'Synchronisation des salles et des fragments de 2046…'}</p>
      {error ? (
        <button className="primary-button" type="button" onClick={onRetry}>
          <RotateCcw size={18} aria-hidden="true" /> Réessayer
        </button>
      ) : (
        <div className="loading-line" aria-hidden="true"><span /></div>
      )}
    </div>
  )
}
