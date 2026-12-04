import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, createFileRoute } from "@tanstack/react-router";
import { ArrowDown, ArrowUp, Check, Clock, Copy, PencilLine, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { MuseumError } from "@/components/museum/MuseumStates";
import {
  AUDIENCES,
  TourBreadcrumb,
  TourError,
  TourFooter,
  TourImage,
  TourLoading,
  TourPage,
  TourStatus,
} from "@/components/museum/TourParts";
import { getRoomColor } from "@/data/museum";
import { cssVars } from "@/components/museum/museum-context";
import { rememberTour } from "@/lib/my-tours";
import {
  deleteStop,
  getVisit,
  moveId,
  patchStop,
  patchVisit,
  reorderStops,
  type Stop,
} from "@/lib/api";

// A visit created by the MCP tool create_personalized_visit. With ?cle=<edit key> it can be edited.
export const Route = createFileRoute("/visite/$id")({
  validateSearch: (search: Record<string, unknown>): { cle?: string } =>
    typeof search["cle"] === "string" && search["cle"] ? { cle: search["cle"] } : {},
  head: () => ({
    meta: [
      { title: "Votre visite personnalisée — Musée 2046" },
      {
        name: "description",
        content: "Un parcours sur mesure à travers les salles du Musée 2046.",
      },
      { property: "og:title", content: "Votre visite personnalisée — Musée 2046" },
      {
        property: "og:description",
        content: "Un parcours sur mesure à travers les salles du Musée 2046.",
      },
      { property: "og:type", content: "website" },
      { name: "robots", content: "noindex" },
    ],
  }),
  component: VisitPage,
  errorComponent: MuseumError,
});

function VisitPage() {
  const { id } = Route.useParams();
  const { cle } = Route.useSearch();
  const queryClient = useQueryClient();
  const key = ["visit", id];
  const query = useQuery({ queryKey: key, queryFn: () => getVisit(id), retry: 1 });
  const [copied, setCopied] = useState(false);
  const loadedTitle = query.data?.visit.title;

  // Remember the visit on this device, so "Vos parcours" and the achievement pages link back to it.
  useEffect(() => {
    if (loadedTitle)
      rememberTour({ kind: "visite", id, title: loadedTitle, ...(cle ? { cle } : {}) });
  }, [id, cle, loadedTitle]);

  const edit = useMutation({
    mutationFn: (action: () => Promise<unknown>) => action(),
    onSettled: () => queryClient.invalidateQueries({ queryKey: key }),
  });

  const copyLink = async () => {
    // The shared link never carries the edit key.
    const url = new URL(window.location.href);
    url.searchParams.delete("cle");
    await navigator.clipboard.writeText(url.toString());
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  };

  if (query.isPending)
    return (
      <TourPage>
        <TourLoading />
      </TourPage>
    );
  if (query.isError)
    return (
      <TourPage>
        <TourError error={query.error} onRetry={() => void query.refetch()} />
      </TourPage>
    );

  const visit = query.data.visit;
  const stops = [...visit.stops].sort((a, b) => a.position - b.position);
  const ids = stops.map((stop) => stop.id);

  return (
    <TourPage>
      {cle && (
        <div className="tour-edit-banner" role="status">
          <PencilLine size={16} aria-hidden="true" />
          <strong>Mode édition</strong>
          <span>Ce lien contient votre clé : ne le partagez pas.</span>
          {edit.isPending && <em>Enregistrement…</em>}
          {edit.isError && <em className="tour-error-text">{(edit.error as Error).message}</em>}
        </div>
      )}

      <TourBreadcrumb current="Visite" />
      <header className="tour-hero">
        <p className="eyebrow">Visite personnalisée</p>
        {cle ? (
          <TitleEditor
            key={visit.title}
            title={visit.title}
            busy={edit.isPending}
            onSave={(title) => edit.mutate(() => patchVisit(id, cle, { title }))}
          />
        ) : (
          <h1>{visit.title}</h1>
        )}
        <p className="tour-duration">
          <Clock size={20} aria-hidden="true" /> {visit.total_minutes} min
          <span> sur {visit.available_minutes} min disponibles</span>
        </p>
        <div className="tour-chips">
          <span className="expo-tag">{AUDIENCES[visit.audience] ?? visit.audience}</span>
          {visit.interests.map((interest) => (
            <span className="expo-tag" key={interest}>
              #{interest}
            </span>
          ))}
        </div>
        <button className="tour-button" type="button" onClick={() => void copyLink()}>
          {copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}
          {copied ? "Lien copié" : "Copier le lien à partager"}
        </button>
      </header>

      {stops.length === 0 ? (
        <p className="tour-empty">Cette visite n’a plus d’étape.</p>
      ) : (
        <ol className="tour-stops">
          {stops.map((stop, index) => (
            <StopItem
              key={stop.id}
              visitId={id}
              stop={stop}
              index={index}
              count={stops.length}
              editKey={cle}
              busy={edit.isPending}
              onPatch={(body) => cle && edit.mutate(() => patchStop(id, stop.id, cle, body))}
              onDelete={() => cle && edit.mutate(() => deleteStop(id, stop.id, cle))}
              onMove={(dir) =>
                cle && edit.mutate(() => reorderStops(id, cle, moveId(ids, stop.id, dir)))
              }
            />
          ))}
        </ol>
      )}
      <TourFooter>
        {stops[0] && (
          <Link
            className="primary-button"
            to="/expo/$id"
            params={{ id: stops[0].achievement.id }}
            search={{ visite: id }}
          >
            Commencer la visite
          </Link>
        )}
      </TourFooter>
    </TourPage>
  );
}

function TitleEditor({
  title,
  busy,
  onSave,
}: {
  title: string;
  busy: boolean;
  onSave: (title: string) => void;
}) {
  const [value, setValue] = useState(title);
  return (
    <form
      className="tour-title-form"
      onSubmit={(event) => {
        event.preventDefault();
        if (value.trim() && value.trim() !== title) onSave(value.trim());
      }}
    >
      <label className="sr-only" htmlFor="visit-title">
        Titre de la visite
      </label>
      <input
        id="visit-title"
        value={value}
        maxLength={120}
        onChange={(event) => setValue(event.target.value)}
      />
      <button className="tour-button" type="submit" disabled={busy}>
        Enregistrer le titre
      </button>
    </form>
  );
}

function StopItem(props: {
  visitId: string;
  stop: Stop;
  index: number;
  count: number;
  editKey: string | undefined;
  busy: boolean;
  onPatch: (body: { duration_minutes?: number; note?: string }) => void;
  onDelete: () => void;
  onMove: (dir: -1 | 1) => void;
}) {
  const { stop, index, count, editKey, busy } = props;
  const a = stop.achievement;
  const [duration, setDuration] = useState(String(stop.duration_minutes));
  const [note, setNote] = useState(stop.note);

  return (
    <li className="tour-stop" style={cssVars({ "--room-color": getRoomColor(a.room.id) })}>
      <span className="tour-stop-number" aria-hidden="true">
        {String(index + 1).padStart(2, "0")}
      </span>
      <article className="tour-stop-card">
        <Link
          className="tour-stop-image"
          to="/expo/$id"
          params={{ id: a.id }}
          search={{ visite: props.visitId }}
          tabIndex={-1}
          aria-hidden="true"
        >
          <TourImage a={a} />
        </Link>
        <div className="tour-stop-body">
          <div className="tour-stop-meta">
            <span className="tour-year">{a.year}</span>
            <TourStatus a={a} />
            <span className="tour-minutes">
              <Clock size={14} aria-hidden="true" /> {stop.duration_minutes} min
            </span>
          </div>
          <h2>
            <span className="sr-only">Étape {index + 1} : </span>
            <Link to="/expo/$id" params={{ id: a.id }} search={{ visite: props.visitId }}>
              {a.title}
            </Link>
          </h2>
          <p className="tour-room">
            <Link to="/salle/$id" params={{ id: a.room.id }}>
              {a.room.name}
            </Link>
          </p>
          <p>{a.summary}</p>
          {stop.reason && <p className="tour-reason">{stop.reason}</p>}
          {stop.note && !editKey && <p className="tour-note">{stop.note}</p>}

          {editKey && (
            <div className="tour-stop-editor">
              <div className="tour-fields">
                <label>
                  Durée (min)
                  <input
                    type="number"
                    min={1}
                    max={120}
                    value={duration}
                    onChange={(event) => setDuration(event.target.value)}
                  />
                </label>
                <label className="tour-field-wide">
                  Note personnelle
                  <input
                    value={note}
                    maxLength={300}
                    onChange={(event) => setNote(event.target.value)}
                  />
                </label>
                <button
                  className="tour-button"
                  type="button"
                  disabled={busy}
                  onClick={() =>
                    props.onPatch({
                      duration_minutes: Math.min(120, Math.max(1, Number(duration) || 1)),
                      note,
                    })
                  }
                >
                  Enregistrer
                </button>
              </div>
              <div className="tour-actions">
                <button
                  className="tour-button"
                  type="button"
                  disabled={busy || index === 0}
                  onClick={() => props.onMove(-1)}
                >
                  <ArrowUp size={16} aria-hidden="true" /> Monter
                </button>
                <button
                  className="tour-button"
                  type="button"
                  disabled={busy || index === count - 1}
                  onClick={() => props.onMove(1)}
                >
                  <ArrowDown size={16} aria-hidden="true" /> Descendre
                </button>
                <button
                  className="tour-button is-danger"
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    if (window.confirm("Retirer cette étape de la visite ?")) props.onDelete();
                  }}
                >
                  <Trash2 size={16} aria-hidden="true" /> Retirer
                </button>
              </div>
            </div>
          )}
        </div>
      </article>
    </li>
  );
}
