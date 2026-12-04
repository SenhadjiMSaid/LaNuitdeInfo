import { motion } from 'framer-motion'
import { ArrowLeft } from 'lucide-react'
import { Link } from '@tanstack/react-router'

export default function NotFoundPage({ data }) {
  const count = data?.achievements.length
  return (
    <motion.main id="contenu" className="not-found" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
      <p className="eyebrow">Archive introuvable · Erreur 404</p>
      <h1>Ce souvenir n’existe pas<br />dans notre ciel.</h1>
      <p>Le fragment demandé s’est peut-être déjà dissous. Le hall conserve encore {count ? `${count} histoires` : 'de nombreuses histoires'} à explorer.</p>
      <Link className="primary-button" to="/museum"><ArrowLeft size={18} aria-hidden="true" /> Revenir au hall</Link>
    </motion.main>
  )
}
