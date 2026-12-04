import { motion } from 'framer-motion'
import { ArrowDown, ArrowRight } from 'lucide-react'

function TypewriterLine({ children, index, reducedMotion }) {
  return (
    <motion.p
      aria-hidden="true"
      initial={reducedMotion ? false : { clipPath: 'inset(0 100% 0 0)', opacity: 0.4 }}
      animate={{ clipPath: 'inset(0 0% 0 0)', opacity: 1 }}
      transition={{ duration: reducedMotion ? 0 : Math.max(0.8, children.length * 0.022), delay: reducedMotion ? 0 : index * 1.25, ease: 'linear' }}
    >
      {children}
    </motion.p>
  )
}

export default function Intro({ recit, perspectiveYear, diving, reducedMotion, onEnter, onSkip }) {
  const lines = recit.split('\n').filter(Boolean)

  return (
    <motion.main
      id="contenu"
      className="intro-screen"
      initial={{ opacity: 0 }}
      animate={{ opacity: diving ? 0 : 1 }}
      exit={{ opacity: 0, scale: 0.985 }}
      transition={{ duration: diving ? 0.7 : 0.5 }}
      aria-label="Introduction au Musée 2046"
    >
      <div className="intro-copy">
        <motion.div
          className="intro-coordinate"
          initial={reducedMotion ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <span>TRANSMISSION 001</span><span>ANNÉE {perspectiveYear}</span>
        </motion.div>
        <p className="sr-only">{recit}</p>
        <div className="intro-story">
          {lines.map((line, index) => (
            <TypewriterLine key={line} index={index} reducedMotion={reducedMotion}>{line}</TypewriterLine>
          ))}
        </div>
        <motion.div
          className="intro-actions"
          initial={reducedMotion ? false : { opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: reducedMotion ? 0 : lines.length * 1.15 + 0.4, duration: 0.4 }}
        >
          <button className="primary-button enter-button" type="button" onClick={onEnter} disabled={diving}>
            <span>{diving ? 'Ouverture du passage…' : 'Entrer dans le musée'}</span>
            <ArrowRight size={20} aria-hidden="true" />
          </button>
          <button className="text-button" type="button" onClick={onSkip} disabled={diving}>
            Passer l’introduction
          </button>
        </motion.div>
      </div>
      <div className="moon-caption" aria-hidden="true">
        <span>01</span>
        <p>LA LUNE<br />GARDIENNE DES ARCHIVES</p>
      </div>
      <div className="intro-scroll-hint" aria-hidden="true"><ArrowDown size={16} /> Une archive à réveiller</div>
    </motion.main>
  )
}
