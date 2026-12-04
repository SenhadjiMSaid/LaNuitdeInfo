import { Link, createFileRoute } from "@tanstack/react-router";
import {
  ArrowUpRight,
  BookOpenCheck,
  GraduationCap,
  Map,
  MessageSquareText,
  PencilLine,
  Search,
  X,
} from "lucide-react";
import { ComposeVisit } from "@/components/museum/ComposeVisit";
import { MuseumError } from "@/components/museum/MuseumStates";
import { RoomIcon } from "@/components/museum/RoomIcon";
import { TourPage } from "@/components/museum/TourParts";
import { cssVars } from "@/components/museum/museum-context";
import { rooms } from "@/data/museum";
import { useMuseumData } from "@/hooks/use-live-museum";
import { useMyTours } from "@/hooks/use-my-tours";
import { forgetTour } from "@/lib/my-tours";

// Hub of the AI guide: what to ask the assistant (MCP), and the visits and quizzes of this browser.
export const Route = createFileRoute("/parcours")({
  head: () => ({
    meta: [
      { title: "Vos parcours — Musée 2046" },
      {
        name: "description",
        content: "Composez une visite sur mesure du Musée 2046, et retrouvez vos visites et quiz.",
      },
      { property: "og:title", content: "Vos parcours — Musée 2046" },
      {
        property: "og:description",
        content: "Visites sur mesure et quiz du Musée 2046.",
      },
      { property: "og:type", content: "website" },
    ],
  }),
  component: ParcoursPage,
  errorComponent: MuseumError,
});

const EXAMPLES = [
  "Prépare-moi une visite de 30 minutes sur l’énergie et l’océan, pour une famille.",
  "Fais un quiz facile de 5 questions sur la santé pour des adolescents.",
  "Compare les réussites sur la Lune et explique ce qui les relie.",
  "Je connais une source sur les batteries au sel : ajoute-la à la fiche.",
];

const ABILITIES = [
  {
    icon: Search,
    title: "Chercher et comparer",
    text: "Trouver des réussites, les comparer, explorer leurs liens.",
  },
  {
    icon: Map,
    title: "Visite sur mesure",
    text: "Un parcours selon votre temps, votre public et vos envies.",
  },
  {
    icon: GraduationCap,
    title: "Quiz éducatif",
    text: "Des questions sourcées, corrigées par le musée.",
  },
  {
    icon: BookOpenCheck,
    title: "Proposer et corriger",
    text: "Nouvelles réussites et sources, relues par l’équipe avant publication.",
  },
];

const dateFormat = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium", timeStyle: "short" });

function ParcoursPage() {
  useMuseumData();
  const tours = useMyTours();

  return (
    <TourPage>
      <header className="tour-hero">
        <p className="eyebrow">Visites et quiz</p>
        <h1>Vos parcours</h1>
        <p>
          Composez une visite à votre mesure, puis retrouvez ici vos visites et vos quiz, sur cet
          appareil.
        </p>
      </header>

      <section id="composer" className="tour-section">
        <ComposeVisit />
      </section>

      <section className="tour-section" aria-labelledby="mine-title">
        <h2 id="mine-title" className="tour-section-title">
          Mes visites et quiz
        </h2>
        {tours.length === 0 ? (
          <p className="tour-empty-note">
            Aucun parcours pour l’instant. Composez votre visite ci-dessus : elle apparaîtra ici.
          </p>
        ) : (
          <ul className="tour-list">
            {tours.map((tour) => (
              <li key={`${tour.kind}-${tour.id}`}>
                <span className="tour-list-kind">
                  {tour.kind === "visite" ? (
                    <Map size={18} aria-hidden="true" />
                  ) : (
                    <GraduationCap size={18} aria-hidden="true" />
                  )}
                  {tour.kind === "visite" ? "Visite" : "Quiz"}
                </span>
                <span className="tour-list-main">
                  {tour.kind === "visite" ? (
                    <Link to="/visite/$id" params={{ id: tour.id }}>
                      {tour.title}
                    </Link>
                  ) : (
                    <Link to="/quiz/$id" params={{ id: tour.id }}>
                      {tour.title}
                    </Link>
                  )}
                  <small>Ouvert le {dateFormat.format(tour.savedAt)}</small>
                </span>
                {tour.kind === "visite" && tour.cle && (
                  <Link
                    className="tour-button"
                    to="/visite/$id"
                    params={{ id: tour.id }}
                    search={{ cle: tour.cle }}
                  >
                    <PencilLine size={16} aria-hidden="true" /> Modifier
                  </Link>
                )}
                <button
                  className="tour-button"
                  type="button"
                  onClick={() => forgetTour(tour.kind, tour.id)}
                  aria-label={`Oublier « ${tour.title} » sur cet appareil`}
                >
                  <X size={16} aria-hidden="true" /> Oublier
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="tour-section" aria-labelledby="ask-title">
        <h2 id="ask-title" className="tour-section-title">
          Avec un assistant IA (serveur MCP)
        </h2>
        <ul className="tour-examples">
          {EXAMPLES.map((example) => (
            <li key={example}>
              <MessageSquareText size={18} aria-hidden="true" />
              <q>{example}</q>
            </li>
          ))}
        </ul>
        <div className="tour-abilities">
          {ABILITIES.map(({ icon: Icon, title, text }) => (
            <div key={title}>
              <Icon size={22} aria-hidden="true" />
              <strong>{title}</strong>
              <p>{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="tour-section" aria-labelledby="explore-title">
        <h2 id="explore-title" className="tour-section-title">
          Ou explorez le musée vous-même
        </h2>
        <div className="tour-room-links">
          <Link className="tour-button" to="/">
            Le hall <ArrowUpRight size={16} aria-hidden="true" />
          </Link>
          {rooms.map((room) => (
            <Link
              key={room.id}
              className="tour-button tour-room-link"
              to="/salle/$id"
              params={{ id: room.id }}
              style={cssVars({ "--room-color": room.couleur })}
            >
              <RoomIcon roomId={room.id} size={16} compact />
              {room.name}
            </Link>
          ))}
        </div>
      </section>
    </TourPage>
  );
}
