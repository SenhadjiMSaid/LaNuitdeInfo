import { Link } from "@tanstack/react-router";
import { Accessibility, MoonStar, Sparkles, Type } from "lucide-react";
import { museum } from "@/data/museum";
import type { AccessibilityPrefs } from "@/hooks/use-accessibility-prefs";

export function AppHeader({ prefs }: { prefs: AccessibilityPrefs }) {
  const { simpleMode, largeText, webglAvailable } = prefs;
  const subtitle = museum.name.split("—")[1]?.trim() || "Souvenirs du futur";
  return (
    <header className="app-header">
      <Link className="brand" to="/" aria-label="Musée 2046, retour au hall">
        <span className="brand-mark" aria-hidden="true">
          <MoonStar size={20} strokeWidth={1.5} />
        </span>
        <span className="brand-copy">
          <strong>
            Musée <span>2046</span>
          </strong>
          <small>{subtitle}</small>
        </span>
      </Link>
      <div className="header-status" aria-hidden="true">
        <span className="status-dot" /> Archive orbitale · {museum.start_year}—{museum.end_year}
      </div>
      <div className="header-actions">
        <Link
          className="header-control guide-link"
          to="/parcours"
          activeProps={{ "aria-current": "page" }}
          title="Composer une visite, retrouver vos visites et quiz"
        >
          <Sparkles size={18} aria-hidden="true" />
          <span>Vos parcours</span>
        </Link>
        <div
          className="accessibility-actions"
          role="group"
          aria-label="Préférences d’accessibilité"
        >
          <button
            className="header-control"
            type="button"
            aria-label="Agrandir le texte"
            aria-pressed={largeText}
            onClick={() => prefs.setLargeText(!largeText)}
            title="Agrandir ou réduire le texte"
          >
            <Type size={18} aria-hidden="true" />
            <span>Agrandir le texte</span>
          </button>
          <button
            className="header-control mode-control"
            type="button"
            aria-label="Mode simple"
            aria-pressed={simpleMode}
            disabled={!webglAvailable}
            onClick={() => prefs.setSimpleMode(!simpleMode)}
            title={
              webglAvailable
                ? "Afficher le musée sans animations 3D"
                : "La 3D n’est pas disponible sur cet appareil : le mode simple reste activé"
            }
          >
            <Accessibility size={18} aria-hidden="true" />
            <span>Mode simple</span>
            <span className="control-state" aria-hidden="true">
              {simpleMode ? "Oui" : "Non"}
            </span>
          </button>
        </div>
      </div>
    </header>
  );
}
