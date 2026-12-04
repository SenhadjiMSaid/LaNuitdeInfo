import { useEffect, useRef } from "react";
import { Link, createFileRoute, notFound, useNavigate } from "@tanstack/react-router";
import { motion } from "framer-motion";
import { ArrowLeft, ArrowRight, ExternalLink, Quote } from "lucide-react";
import { AchievementImage } from "@/components/museum/AchievementImage";
import { LoadingScreen, MuseumError, MuseumNotFound } from "@/components/museum/MuseumStates";
import { RoomIcon } from "@/components/museum/RoomIcon";
import { StatusBadge } from "@/components/museum/StatusBadge";
import { TourTrail } from "@/components/museum/TourTrail";
import { motionVars, useMuseum } from "@/components/museum/museum-context";
import {
  achievementsOfRoom,
  getAchievement,
  getDomainName,
  getRoom,
  getRoomColor,
  museum,
} from "@/data/museum";
import { useMuseumData } from "@/hooks/use-live-museum";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
type ExpoSearch = { visite?: string; quiz?: string };

export const Route = createFileRoute("/expo/$id")({
  // Opened from a visit or a quiz: the page shows the way back (and the next stop of a visit).
  validateSearch: (search: Record<string, unknown>): ExpoSearch => {
    const out: ExpoSearch = {};
    if (typeof search["visite"] === "string" && UUID.test(search["visite"]))
      out.visite = search["visite"];
    if (typeof search["quiz"] === "string" && UUID.test(search["quiz"])) out.quiz = search["quiz"];
    return out;
  },
  loader: ({ params }) => {
    const achievement = getAchievement(params.id);
    // An achievement approved after the build only exists in the live museum: the page waits for it.
    if (!achievement) {
      if (!/^[a-z0-9-]{1,64}$/i.test(params.id)) throw notFound();
      return null;
    }
    return {
      title: achievement.title,
      year: achievement.year,
      description: achievement.description,
    };
  },
  head: ({ loaderData }) => {
    if (!loaderData) {
      return {
        meta: [
          { title: "Souvenir introuvable — Musée 2046" },
          { name: "robots", content: "noindex" },
        ],
      };
    }
    const title = `${loaderData.title} (${loaderData.year}) — Musée 2046`;
    return {
      meta: [
        { title },
        { name: "description", content: loaderData.description },
        { property: "og:title", content: title },
        { property: "og:description", content: loaderData.description },
        { property: "og:type", content: "article" },
        { name: "twitter:card", content: "summary_large_image" },
      ],
    };
  },
  component: ExpoPage,
  errorComponent: MuseumError,
  notFoundComponent: MuseumNotFound,
});

function sourceLabel(source: string, index: number) {
  try {
    return `Source ${index + 1} · ${new URL(source).hostname.replace(/^www\./, "")}`;
  } catch {
    return `Source ${index + 1}`;
  }
}

// Retire le préfixe « Regard imaginé depuis 2046 : » et les guillemets :
// la citation affiche déjà sa provenance en dessous.
function perspectiveQuote(text: string) {
  return text
    .replace(/^[^:«]*depuis \d{4}\s*:\s*/, "")
    .replace(/^«\s*/, "")
    .replace(/\s*»$/, "");
}

function ExpoPage() {
  const { id } = Route.useParams();
  const { visite, quiz } = Route.useSearch();
  const navigate = useNavigate();
  const { simpleMode, reducedMotion } = useMuseum();
  const { liveState } = useMuseumData();
  const titleRef = useRef<HTMLHeadingElement>(null);
  const achievement = getAchievement(id);
  const roomAchievements = achievement ? achievementsOfRoom(achievement.room_id) : [];
  const index = roomAchievements.findIndex((item) => item.id === id);
  const total = roomAchievements.length;
  const previous = total > 1 ? roomAchievements[(index - 1 + total) % total] : undefined;
  const next = total > 1 ? roomAchievements[(index + 1) % total] : undefined;
  const roomId = achievement?.room_id;
  const previousId = previous?.id;
  const nextId = next?.id;

  useEffect(() => {
    if (!roomId) return undefined;
    titleRef.current?.focus({ preventScroll: true });
    // La fiche défile dans le cadre du musée, pas dans la fenêtre : on la remet en haut à chaque fiche.
    document.querySelector(".museum-shell")?.scrollTo({ top: 0, behavior: "instant" });
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        void navigate({ to: "/salle/$id", params: { id: roomId } });
        return;
      }
      if (!event.altKey) return;
      const targetId =
        event.key === "ArrowLeft" ? previousId : event.key === "ArrowRight" ? nextId : undefined;
      if (targetId) {
        event.preventDefault();
        void navigate({ to: "/expo/$id", params: { id: targetId } });
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [id, roomId, previousId, nextId, navigate]);

  if (!achievement) return liveState === "static" ? <LoadingScreen /> : <MuseumNotFound />;

  const room = getRoom(achievement.room_id);
  const details = [
    { key: "probleme", heading: "Problème", text: achievement.problem },
    { key: "solution", heading: "Solution", text: achievement.solution },
    { key: "description", heading: "Description", text: achievement.description },
    { key: "impact", heading: "Impact", text: achievement.impact },
  ];

  return (
    <motion.main
      key={achievement.id}
      id="contenu"
      className={`expo-route ${simpleMode ? "expo-simple" : ""}`}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: reducedMotion ? 0 : 0.2 }}
      style={motionVars({ "--room-color": getRoomColor(achievement.room_id) })}
    >
      <article className="expo-full" aria-labelledby="expo-title">
        <header className="expo-hero">
          <AchievementImage achievement={achievement} priority className="expo-hero-image" />
          <div className="expo-hero-shade" aria-hidden="true" />
          <Link
            className="back-link expo-back"
            to="/salle/$id"
            params={{ id: achievement.room_id }}
          >
            <ArrowLeft size={17} aria-hidden="true" /> Retour à la salle
          </Link>
          <div className="expo-hero-content">
            {room && (
              <Link className="expo-room-link" to="/salle/$id" params={{ id: room.id }}>
                <RoomIcon roomId={room.id} size={20} compact />
                {room.name}
              </Link>
            )}
            <p className="expo-hero-year">{achievement.year}</p>
            <h1 id="expo-title" ref={titleRef} tabIndex={-1}>
              {achievement.title}
            </h1>
            <div className="expo-hero-meta">
              <StatusBadge status={achievement.reality_status} />
              {achievement.tags.map((tag) => (
                <span className="expo-tag" key={tag}>
                  #{tag}
                </span>
              ))}
            </div>
          </div>
        </header>

        <TourTrail achievementId={achievement.id} visite={visite} quiz={quiz} placement="top" />

        <div className="expo-content">
          <div className="expo-main-column">
            {details.map(({ key, heading, text }) => (
              <section key={key} aria-labelledby={`expo-${key}`}>
                <h2 id={`expo-${key}`}>{heading}</h2>
                <p>{text}</p>
              </section>
            ))}
          </div>

          <aside className="expo-facts" aria-label="Informations sur la réussite">
            <dl>
              <div>
                <dt>Année</dt>
                <dd>{achievement.year}</dd>
              </div>
              <div>
                <dt>Domaine</dt>
                <dd>{getDomainName(achievement.domain)}</dd>
              </div>
              {room && (
                <div>
                  <dt>Salle</dt>
                  <dd>
                    <Link to="/salle/$id" params={{ id: room.id }}>
                      {room.name}
                    </Link>
                  </dd>
                </div>
              )}
            </dl>
            {achievement.real_world_inspiration && (
              <section>
                <h2>Dans le monde réel</h2>
                <p>{achievement.real_world_inspiration}</p>
              </section>
            )}
            {achievement.sources.length > 0 && (
              <section>
                <h2>Sources</h2>
                <ul className="expo-sources">
                  {achievement.sources.map((source, sourceIndex) => (
                    <li key={source}>
                      <a href={source} target="_blank" rel="noopener noreferrer">
                        {sourceLabel(source, sourceIndex)}
                        <ExternalLink size={15} aria-hidden="true" />
                        <span className="sr-only"> (nouvel onglet)</span>
                      </a>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </aside>
        </div>

        <blockquote className="expo-perspective">
          <Quote size={24} strokeWidth={1.5} aria-hidden="true" />
          <p>{perspectiveQuote(achievement.historical_perspective)}</p>
          <cite>Regard imaginé depuis {museum.perspective_year}</cite>
        </blockquote>

        {achievement.reality_status !== "existing" && (
          <p className="expo-disclaimer">{museum.disclaimer}</p>
        )}

        <TourTrail achievementId={achievement.id} visite={visite} quiz={quiz} placement="bottom" />

        {previous && next && (
          <nav className="expo-navigation" aria-label="Parcourir les réussites de la salle">
            <Link className="expo-nav-card" to="/expo/$id" params={{ id: previous.id }}>
              <AchievementImage achievement={previous} decorative />
              <span>
                <small>
                  <ArrowLeft size={16} aria-hidden="true" /> Précédente
                </small>
                <strong>{previous.title}</strong>
                <em>{previous.year}</em>
              </span>
            </Link>
            <Link className="expo-nav-card is-next" to="/expo/$id" params={{ id: next.id }}>
              <AchievementImage achievement={next} decorative />
              <span>
                <small>
                  Suivante <ArrowRight size={16} aria-hidden="true" />
                </small>
                <strong>{next.title}</strong>
                <em>{next.year}</em>
              </span>
            </Link>
          </nav>
        )}
      </article>
    </motion.main>
  );
}
