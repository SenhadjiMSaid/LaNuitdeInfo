import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { ArrowLeft, ArrowRight, GraduationCap, Map } from "lucide-react";
import { useEffect, useState } from "react";
import { getVisit } from "@/lib/api";
import { findTour } from "@/lib/my-tours";

/**
 * On an achievement page opened from a visit (?visite=) or a quiz (?quiz=): the way back,
 * and for a visit the previous and next stops.
 */
export function TourTrail({
  achievementId,
  visite,
  quiz,
  placement,
}: {
  achievementId: string;
  visite?: string | undefined;
  quiz?: string | undefined;
  placement: "top" | "bottom";
}) {
  if (visite)
    return <VisitTrail visitId={visite} achievementId={achievementId} placement={placement} />;
  if (quiz) return <QuizTrail quizId={quiz} />;
  return null;
}

function useSavedTitle(kind: "visite" | "quiz", id: string) {
  const [saved, setSaved] = useState<{ title?: string; cle?: string }>({});
  useEffect(() => {
    const tour = findTour(kind, id);
    setSaved({
      ...(tour?.title ? { title: tour.title } : {}),
      ...(tour?.cle ? { cle: tour.cle } : {}),
    });
  }, [kind, id]);
  return saved;
}

function VisitTrail({
  visitId,
  achievementId,
  placement,
}: {
  visitId: string;
  achievementId: string;
  placement: "top" | "bottom";
}) {
  const saved = useSavedTitle("visite", visitId);
  const query = useQuery({
    queryKey: ["visit", visitId],
    queryFn: () => getVisit(visitId),
    retry: 1,
  });
  const stops = [...(query.data?.visit.stops ?? [])].sort((a, b) => a.position - b.position);
  const index = stops.findIndex((stop) => stop.achievement.id === achievementId);
  const previous = index > 0 ? stops[index - 1] : undefined;
  const next = index >= 0 ? stops[index + 1] : undefined;
  const title = query.data?.visit.title ?? saved.title ?? "Votre visite";
  const backSearch = saved.cle ? { cle: saved.cle } : {};

  return (
    <nav className={`tour-trail is-${placement}`} aria-label="Votre visite">
      <Link
        className="tour-trail-back"
        to="/visite/$id"
        params={{ id: visitId }}
        search={backSearch}
      >
        <Map size={16} aria-hidden="true" />
        <span>
          <small>{index >= 0 ? `Étape ${index + 1} sur ${stops.length}` : "Visite"}</small>
          {title}
        </span>
      </Link>
      <div className="tour-trail-steps">
        {previous && (
          <Link
            className="tour-button"
            to="/expo/$id"
            params={{ id: previous.achievement.id }}
            search={{ visite: visitId }}
          >
            <ArrowLeft size={16} aria-hidden="true" /> Étape précédente
          </Link>
        )}
        {next ? (
          <Link
            className="primary-button"
            to="/expo/$id"
            params={{ id: next.achievement.id }}
            search={{ visite: visitId }}
          >
            Étape suivante : {next.achievement.title} <ArrowRight size={16} aria-hidden="true" />
          </Link>
        ) : (
          index >= 0 && (
            <Link
              className="primary-button"
              to="/visite/$id"
              params={{ id: visitId }}
              search={backSearch}
            >
              Fin de la visite <ArrowRight size={16} aria-hidden="true" />
            </Link>
          )
        )}
      </div>
    </nav>
  );
}

function QuizTrail({ quizId }: { quizId: string }) {
  const saved = useSavedTitle("quiz", quizId);
  return (
    <nav className="tour-trail" aria-label="Votre quiz">
      <Link className="tour-trail-back" to="/quiz/$id" params={{ id: quizId }}>
        <GraduationCap size={16} aria-hidden="true" />
        <span>
          <small>Retour au quiz</small>
          {saved.title ?? "Votre quiz"}
        </span>
      </Link>
    </nav>
  );
}
