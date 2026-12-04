import { Link, useRouter, type ErrorComponentProps } from "@tanstack/react-router";
import { ArrowLeft, RotateCcw } from "lucide-react";
import { useEffect } from "react";
import { achievements } from "@/data/museum";
import { reportLovableError } from "@/lib/lovable-error-reporting";

export function LoadingScreen() {
  return (
    <div className="loading-screen" role="status" aria-live="polite">
      <div className="loader-orbit" aria-hidden="true">
        <span />
      </div>
      <p className="eyebrow">Connexion à l’archive</p>
      <div className="loading-title">Ouverture des souvenirs</div>
      <p>Synchronisation des salles et des fragments de 2046…</p>
      <div className="loading-line" aria-hidden="true">
        <span />
      </div>
    </div>
  );
}

export function MuseumNotFound() {
  return (
    <main id="contenu" className="not-found">
      <p className="eyebrow">Archive introuvable · Erreur 404</p>
      <h1>
        Ce souvenir n’existe pas
        <br />
        dans notre ciel.
      </h1>
      <p>
        Le fragment demandé s’est peut-être déjà dissous. Le hall conserve encore{" "}
        {achievements.length} histoires à explorer.
      </p>
      <Link className="primary-button" to="/">
        <ArrowLeft size={18} aria-hidden="true" /> Revenir au hall
      </Link>
    </main>
  );
}

export function MuseumError({ error, reset }: ErrorComponentProps) {
  const router = useRouter();
  useEffect(() => {
    console.error(error);
    reportLovableError(error, { boundary: "museum_error_component" });
  }, [error]);

  return (
    <main id="contenu" className="not-found" role="alert">
      <p className="eyebrow">Connexion à l’archive interrompue</p>
      <h1>
        Le souvenir reste
        <br />
        hors de portée.
      </h1>
      <p>Cette page n’a pas pu s’afficher. Vous pouvez réessayer ou revenir au hall.</p>
      <div className="error-actions">
        <button
          className="primary-button"
          type="button"
          onClick={() => {
            router.invalidate();
            reset();
          }}
        >
          <RotateCcw size={18} aria-hidden="true" /> Réessayer
        </button>
        <a className="text-button" href="/">
          Revenir au hall
        </a>
      </div>
    </main>
  );
}
