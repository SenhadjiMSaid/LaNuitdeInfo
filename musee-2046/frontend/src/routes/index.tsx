import { useCallback, useEffect, useState } from "react";
import { Link, createFileRoute } from "@tanstack/react-router";
import { motion } from "framer-motion";
import { ArrowUpRight, MousePointer2, RotateCcw, Sparkles, ZoomIn, ZoomOut } from "lucide-react";
import { AchievementImage } from "@/components/museum/AchievementImage";
import { MuseumError, MuseumNotFound } from "@/components/museum/MuseumStates";
import { RoomIcon } from "@/components/museum/RoomIcon";
import { Timeline } from "@/components/museum/Timeline";
import { YearPanel } from "@/components/museum/YearPanel";
import { cssVars, useMuseum, usePageMotion } from "@/components/museum/museum-context";
import {
  achievements,
  achievementsOfRoom,
  filterByStatus,
  museum,
  rooms,
  toStatusSearch,
  validateStatusSearch,
  type StatusFilterValue,
} from "@/data/museum";
import { useMuseumData } from "@/hooks/use-live-museum";
import { useMyTours } from "@/hooks/use-my-tours";

const DESCRIPTION = `${museum.description} ${rooms.length} salles, ${achievements.length} réussites et une frise du temps de ${museum.start_year} à ${museum.end_year}.`;

// La page d'accueil ne déclare pas d'og:image : l'hébergement fournit l'aperçu du projet.
export const Route = createFileRoute("/")({
  validateSearch: validateStatusSearch,
  head: () => ({
    meta: [
      { title: museum.name },
      { name: "description", content: DESCRIPTION },
      { property: "og:title", content: museum.name },
      { property: "og:description", content: DESCRIPTION },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: HallPage,
  errorComponent: MuseumError,
  notFoundComponent: MuseumNotFound,
});

// Demande à la scène 3D du hall de rapprocher (< 1) ou d'éloigner (> 1) la caméra.
const zoom = (detail: number | "reset") =>
  window.dispatchEvent(new CustomEvent("musee-zoom", { detail }));

function HallPage() {
  useMuseumData();
  const myTours = useMyTours();
  const { simpleMode } = useMuseum();
  const pageMotion = usePageMotion();
  const { statut } = Route.useSearch();
  const navigate = Route.useNavigate();
  const statusFilter: StatusFilterValue = statut ?? "all";
  const [selectedYear, setSelectedYear] = useState<number | null>(null);
  const [zoomed, setZoomed] = useState(false);
  const closeYear = useCallback(() => setSelectedYear(null), []);

  useEffect(() => {
    const onZoomed = (event: Event) => setZoomed(Boolean((event as CustomEvent<boolean>).detail));
    window.addEventListener("musee-zoomed", onZoomed);
    return () => window.removeEventListener("musee-zoomed", onZoomed);
  }, []);

  const setStatusFilter = (value: StatusFilterValue) =>
    void navigate({ to: ".", search: toStatusSearch(value), replace: true, resetScroll: false });

  const timeline = (
    <Timeline
      selectedYear={selectedYear}
      onSelect={setSelectedYear}
      statusFilter={statusFilter}
      onStatusFilterChange={setStatusFilter}
    />
  );
  const yearPanel = (
    <YearPanel
      year={selectedYear}
      achievements={filterByStatus(achievements, statusFilter)}
      onClose={closeYear}
    />
  );

  if (simpleMode) {
    return (
      <motion.main id="contenu" className="simple-page simple-home" {...pageMotion}>
        <section className="simple-hero">
          <p className="eyebrow">Archive orbitale · Fiction spéculative</p>
          <h1>{museum.name}</h1>
          <p className="simple-recit">{museum.description}</p>
          <p className="section-note">
            {rooms.length} salles. {achievements.length} réussites. Des souvenirs à rendre lisibles
            avant qu’ils ne disparaissent.
          </p>
          <p className="museum-disclaimer">{museum.disclaimer}</p>
        </section>
        <section className="simple-section" aria-labelledby="rooms-title">
          <div className="section-heading">
            <p className="eyebrow">Le hall</p>
            <h2 id="rooms-title">Choisir une salle</h2>
          </div>
          <div className="room-grid">
            {rooms.map((room, index) => {
              const cover = achievementsOfRoom(room.id).find((item) => item.image);
              return (
                <Link
                  className="room-card"
                  to="/salle/$id"
                  params={{ id: room.id }}
                  search={toStatusSearch(statusFilter)}
                  key={room.id}
                  style={cssVars({ "--room-color": room.couleur })}
                >
                  <span className="room-number">Pavillon {String(index + 1).padStart(2, "0")}</span>
                  <RoomIcon roomId={room.id} size={26} className="room-shape" />
                  <span className="room-thumbnail">
                    <AchievementImage
                      achievement={{
                        image: cover?.image ?? "",
                        image_alt: "",
                        room_id: room.id,
                        title: room.name,
                      }}
                      decorative
                      loading={index < 4 ? "eager" : "lazy"}
                    />
                  </span>
                  <h3>{room.name}</h3>
                  <p>{room.description}</p>
                  <span className="room-link">
                    Ouvrir la salle <ArrowUpRight size={18} aria-hidden="true" />
                  </span>
                </Link>
              );
            })}
          </div>
        </section>
        <section className="simple-section guide-teaser" aria-labelledby="guide-title">
          <div className="section-heading">
            <p className="eyebrow">Visite sur mesure</p>
            <h2 id="guide-title">Une visite composée pour vous</h2>
          </div>
          <p>
            Choisissez votre temps et vos sujets : le musée compose un parcours, salle par salle.
          </p>
          <div className="error-actions">
            <Link className="primary-button" to="/parcours" hash="composer">
              <Sparkles size={18} aria-hidden="true" /> Composer ma visite
            </Link>
            {myTours.length > 0 && (
              <Link className="text-button" to="/parcours">
                Vos parcours ({myTours.length})
              </Link>
            )}
          </div>
        </section>
        {yearPanel}
        {timeline}
      </motion.main>
    );
  }

  return (
    <motion.main
      id="contenu"
      className={`hall-interface ${zoomed ? "is-zoomed" : ""}`}
      {...pageMotion}
    >
      <section className="hall-heading" aria-labelledby="hall-title">
        <p className="eyebrow">Le hall · Cœur de mémoire</p>
        <h1 id="hall-title">
          Que voulez-vous
          <br />
          <em>ne pas oublier ?</em>
        </h1>
        <p>{museum.description}</p>
        <div className="gesture-hint">
          <MousePointer2 size={16} aria-hidden="true" /> Glissez pour observer · Molette pour zoomer
          · Sélectionnez pour entrer
        </div>
        <Link className="hall-guide-link" to="/parcours" hash="composer">
          <Sparkles size={16} aria-hidden="true" />
          Composer ma visite
          <ArrowUpRight size={16} aria-hidden="true" />
        </Link>
        <p className="museum-disclaimer hall-disclaimer">{museum.disclaimer}</p>
      </section>

      <div className="zoom-controls glass-panel" role="group" aria-label="Zoom sur le hall">
        <button
          className="icon-button"
          type="button"
          onClick={() => zoom(0.8)}
          aria-label="Zoomer"
          title="Zoomer"
        >
          <ZoomIn size={18} aria-hidden="true" />
        </button>
        <button
          className="icon-button"
          type="button"
          onClick={() => zoom(1.25)}
          aria-label="Dézoomer"
          title="Dézoomer"
        >
          <ZoomOut size={18} aria-hidden="true" />
        </button>
        <button
          className="icon-button"
          type="button"
          onClick={() => zoom("reset")}
          aria-label="Revenir à la vue d’ensemble"
          title="Vue d’ensemble"
        >
          <RotateCcw size={17} aria-hidden="true" />
        </button>
      </div>

      {yearPanel}
      {timeline}
    </motion.main>
  );
}
