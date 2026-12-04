import { Link, createFileRoute, notFound } from "@tanstack/react-router";
import { motion } from "framer-motion";
import { ArrowLeft, ArrowUpRight, Focus } from "lucide-react";
import { AchievementImage } from "@/components/museum/AchievementImage";
import { MuseumError, MuseumNotFound } from "@/components/museum/MuseumStates";
import { RoomIcon } from "@/components/museum/RoomIcon";
import { StatusBadge } from "@/components/museum/StatusBadge";
import { StatusFilter } from "@/components/museum/StatusFilter";
import { motionVars, useMuseum, usePageMotion } from "@/components/museum/museum-context";
import {
  achievementsOfRoom,
  filterByStatus,
  getRoom,
  rooms,
  toStatusSearch,
  validateStatusSearch,
  type StatusFilterValue,
} from "@/data/museum";
import { useMuseumData } from "@/hooks/use-live-museum";

export const Route = createFileRoute("/salle/$id")({
  validateSearch: validateStatusSearch,
  loader: ({ params }) => {
    const room = getRoom(params.id);
    if (!room) throw notFound();
    return {
      name: room.name,
      description: room.description,
      count: achievementsOfRoom(room.id).length,
    };
  },
  head: ({ loaderData }) => {
    if (!loaderData) {
      return {
        meta: [{ title: "Salle introuvable — Musée 2046" }, { name: "robots", content: "noindex" }],
      };
    }
    const title = `${loaderData.name} — Musée 2046`;
    const description = `${loaderData.description} ${loaderData.count} réussites à découvrir dans cette salle du Musée 2046.`;
    return {
      meta: [
        { title },
        { name: "description", content: description },
        { property: "og:title", content: title },
        { property: "og:description", content: description },
        { property: "og:type", content: "website" },
        { name: "twitter:card", content: "summary_large_image" },
      ],
    };
  },
  component: RoomPage,
  errorComponent: MuseumError,
  notFoundComponent: MuseumNotFound,
});

function RoomPage() {
  useMuseumData();
  const { id } = Route.useParams();
  const { statut } = Route.useSearch();
  const navigate = Route.useNavigate();
  const { simpleMode } = useMuseum();
  const pageMotion = usePageMotion();
  const room = getRoom(id);
  if (!room) return <MuseumNotFound />;

  const statusFilter: StatusFilterValue = statut ?? "all";
  const roomAchievements = achievementsOfRoom(room.id);
  const visible = filterByStatus(roomAchievements, statusFilter);
  const setStatusFilter = (value: StatusFilterValue) =>
    void navigate({ to: ".", search: toStatusSearch(value), replace: true, resetScroll: false });

  return (
    <motion.main
      id="contenu"
      className={simpleMode ? "simple-page room-simple" : "room-interface"}
      {...pageMotion}
      style={motionVars({ "--room-color": room.couleur })}
    >
      <section className="room-heading">
        <Link className="back-link" to="/" search={toStatusSearch(statusFilter)}>
          <ArrowLeft size={17} aria-hidden="true" /> Retour au hall
        </Link>
        <p className="eyebrow">Pavillon · {String(rooms.indexOf(room) + 1).padStart(2, "0")}</p>
        <div className="room-title-line">
          <RoomIcon roomId={room.id} size={28} />
          <h1>{room.name}</h1>
        </div>
        <p>{room.description}</p>
        <StatusFilter
          value={statusFilter}
          onChange={setStatusFilter}
          id={`room-status-${room.id}`}
        />
        {!simpleMode && (
          <span className="memory-instruction">
            <Focus size={16} aria-hidden="true" /> Survolez ou focalisez une carte pour raviver le
            souvenir.
          </span>
        )}
      </section>

      {simpleMode ? (
        <section className="simple-section" aria-labelledby="memories-title">
          <div className="section-heading">
            <p className="eyebrow">
              {visible.length} archive{visible.length > 1 ? "s" : ""} affichée
              {visible.length > 1 ? "s" : ""} sur {roomAchievements.length}
            </p>
            <h2 id="memories-title">Cartes-souvenirs</h2>
          </div>
          {visible.length ? (
            <div className="memory-grid">
              {visible.map((achievement, index) => (
                <Link
                  className="memory-card simple-memory-card"
                  to="/expo/$id"
                  params={{ id: achievement.id }}
                  key={achievement.id}
                >
                  <span className="memory-image-wrap">
                    <AchievementImage
                      achievement={achievement}
                      loading={index < 3 ? "eager" : "lazy"}
                    />
                    <StatusBadge status={achievement.reality_status} />
                  </span>
                  <span className="memory-content">
                    <span className="memory-year">{achievement.year}</span>
                    <strong>{achievement.title}</strong>
                    <span className="memory-open">
                      Lire le souvenir <ArrowUpRight size={17} aria-hidden="true" />
                    </span>
                  </span>
                </Link>
              ))}
            </div>
          ) : (
            <p className="empty-filter">
              Aucune réussite de cette salle ne correspond à ce statut.
            </p>
          )}
        </section>
      ) : (
        <nav className="memory-index glass-panel" aria-label="Accès clavier aux cartes-souvenirs">
          <p className="eyebrow">
            Archives de la salle{" "}
            <span>
              {visible.length} / {roomAchievements.length}
            </span>
          </p>
          <div>
            {visible.map((achievement) => (
              <Link to="/expo/$id" params={{ id: achievement.id }} key={achievement.id}>
                <span>{achievement.year}</span>
                <strong>{achievement.title}</strong>
                <ArrowUpRight size={15} aria-hidden="true" />
              </Link>
            ))}
          </div>
          {!visible.length && <p className="empty-filter">Aucune archive pour ce filtre.</p>}
        </nav>
      )}
    </motion.main>
  );
}
