import { Link } from "@tanstack/react-router";
import { ArrowLeft, ChevronRight, RotateCcw, Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { AchievementImage } from "./AchievementImage";
import { StatusBadge } from "./StatusBadge";
import { getAchievement, parseStatus } from "@/data/museum";
import { ApiError, type ApiAchievement } from "@/lib/api";

/** Pieces shared by the pages the MCP tools create: personalised visits and quizzes. */

export function TourPage({ children }: { children: ReactNode }) {
  return (
    <main id="contenu" className="tour-page">
      {children}
    </main>
  );
}

/** "Hall › Vos parcours › <current>": where the page sits in the site. */
export function TourBreadcrumb({ current }: { current?: string }) {
  return (
    <nav className="tour-breadcrumb" aria-label="Fil d’Ariane">
      <Link to="/">Le hall</Link>
      <ChevronRight size={14} aria-hidden="true" />
      {current ? (
        <>
          <Link to="/parcours">Vos parcours</Link>
          <ChevronRight size={14} aria-hidden="true" />
          <span aria-current="page">{current}</span>
        </>
      ) : (
        <span aria-current="page">Vos parcours</span>
      )}
    </nav>
  );
}

/** End of a visit or quiz: where to go next. */
export function TourFooter({ children }: { children?: ReactNode }) {
  return (
    <nav className="tour-footer" aria-label="Continuer">
      {children}
      <Link className="tour-button" to="/parcours">
        <Sparkles size={16} aria-hidden="true" /> Tous vos parcours
      </Link>
      <Link className="text-button" to="/">
        <ArrowLeft size={16} aria-hidden="true" /> Revenir au hall
      </Link>
    </nav>
  );
}

/** An API card drawn with the site's own picture (or the room-coloured fallback). */
export function TourImage({ a, className }: { a: ApiAchievement; className?: string }) {
  const local = getAchievement(a.id);
  return (
    <AchievementImage
      achievement={{
        image: local?.image || a.image_url || "",
        image_alt: a.image_alt || local?.image_alt || a.title,
        room_id: a.room.id,
        title: a.title,
      }}
      className={className ?? ""}
    />
  );
}

export function TourStatus({ a }: { a: Pick<ApiAchievement, "reality_status"> }) {
  const status = parseStatus(a.reality_status);
  return status ? <StatusBadge status={status} /> : null;
}

export function TourLoading() {
  return (
    <div className="tour-state" role="status">
      <div className="loader-orbit" aria-hidden="true">
        <span />
      </div>
      <p className="eyebrow">Connexion à l’archive</p>
      <h1>Le musée s’éveille…</h1>
      <p>Le premier chargement peut prendre jusqu’à une minute si le serveur était en veille.</p>
    </div>
  );
}

export function TourError({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const missing = error instanceof ApiError && error.status === 404;
  return (
    <div className="tour-state" role="alert">
      <p className="eyebrow">
        {missing ? "Archive introuvable · Erreur 404" : "Connexion interrompue"}
      </p>
      <h1>{missing ? "Cette page n’existe pas ou plus." : "Le musée reste silencieux."}</h1>
      <p>
        {missing
          ? "Le lien est peut-être incomplet. Vous pouvez composer une nouvelle visite depuis « Vos parcours »."
          : error instanceof Error
            ? error.message
            : "Une erreur est survenue."}
      </p>
      <div className="error-actions">
        {!missing && (
          <button className="primary-button" type="button" onClick={onRetry}>
            <RotateCcw size={18} aria-hidden="true" /> Réessayer
          </button>
        )}
        <Link className="text-button" to="/">
          <ArrowLeft size={16} aria-hidden="true" /> Revenir au hall
        </Link>
      </div>
    </div>
  );
}

export const AUDIENCES: Record<string, string> = {
  families: "Familles",
  adults: "Adultes",
  teens: "Adolescents",
  children: "Enfants",
  students: "Étudiants",
  experts: "Spécialistes",
};
