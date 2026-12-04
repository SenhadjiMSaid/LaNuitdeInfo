import { Button } from '@/components/ui/button'
import { Accessibility, MoonStar, Type } from 'lucide-react'
import { Link } from '@tanstack/react-router'

export default function AppHeader({ museeName, startYear, endYear, simpleMode, onSimpleMode, largeText, onLargeText }) {
  return (
    <header className="app-header">
      <Link className="brand" to="/museum" aria-label="Musée 2046, retour au hall">
        <span className="brand-mark" aria-hidden="true"><MoonStar size={20} strokeWidth={1.5} /></span>
        <span className="brand-copy">
          <strong>Musée <span>2046</span></strong>
          <small>{museeName?.split('—')[1]?.trim() || 'Souvenirs du futur'}</small>
        </span>
      </Link>
      <div className="header-status" aria-hidden="true">
        <span className="status-dot" /> Archive orbitale{startYear && endYear ? ` · ${startYear}—${endYear}` : ''}
      </div>
      <div className="accessibility-actions" aria-label="Préférences d’accessibilité">
        <Button variant="ghost"
          className="header-control"
          type="button"
          aria-pressed={largeText}
          onClick={() => onLargeText(!largeText)}
          title="Agrandir ou réduire le texte"
        >
          <Type size={18} aria-hidden="true" />
          <span>Agrandir le texte</span>
        </Button>
        <Button variant="ghost"
          className="header-control mode-control"
          type="button"
          aria-pressed={simpleMode}
          onClick={() => onSimpleMode(!simpleMode)}
          title="Afficher le musée sans animations 3D"
        >
          <Accessibility size={18} aria-hidden="true" />
          <span>Mode simple</span>
          <span className="control-state" aria-hidden="true">{simpleMode ? 'Oui' : 'Non'}</span>
        </Button>
      </div>
    </header>
  )
}
