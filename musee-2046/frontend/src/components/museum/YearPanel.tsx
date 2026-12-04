import { useEffect } from "react";
import { Link } from "@tanstack/react-router";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowUpRight, X } from "lucide-react";
import type { Achievement } from "@/data/museum";
import { AchievementImage } from "./AchievementImage";
import { useMuseum } from "./museum-context";
import { StatusBadge } from "./StatusBadge";

export function YearPanel({
  year,
  achievements,
  onClose,
}: {
  year: number | null;
  achievements: Achievement[];
  onClose: () => void;
}) {
  const { reducedMotion } = useMuseum();
  const matches = achievements.filter((achievement) => achievement.year === year);
  const many = matches.length > 1 ? "s" : "";

  useEffect(() => {
    if (year === null) return undefined;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [year, onClose]);

  return (
    <AnimatePresence>
      {year !== null && (
        <motion.section
          key={year}
          className="year-panel glass-panel"
          aria-labelledby="year-panel-title"
          aria-live="polite"
          initial={reducedMotion ? { opacity: 0 } : { opacity: 0, y: 14, scale: 0.98 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={reducedMotion ? { opacity: 0 } : { opacity: 0, y: 8, scale: 0.98 }}
          transition={{ duration: reducedMotion ? 0 : 0.24 }}
        >
          <div className="year-panel-heading">
            <div>
              <p className="eyebrow">
                {matches.length
                  ? `${matches.length} souvenir${many} retrouvé${many}`
                  : "Aucun souvenir pour ce filtre"}
              </p>
              <h2 id="year-panel-title">{year}</h2>
            </div>
            <button
              className="icon-button"
              type="button"
              onClick={onClose}
              aria-label="Fermer le panneau de cette année"
            >
              <X size={19} aria-hidden="true" />
            </button>
          </div>
          {matches.length ? (
            <div className="year-results">
              {matches.map((achievement) => (
                <Link
                  className="year-result"
                  to="/expo/$id"
                  params={{ id: achievement.id }}
                  key={achievement.id}
                >
                  <span className="year-result-image">
                    <AchievementImage achievement={achievement} decorative loading="eager" />
                  </span>
                  <span className="year-result-copy">
                    <strong>{achievement.title}</strong>
                    <StatusBadge status={achievement.reality_status} />
                  </span>
                  <ArrowUpRight size={18} aria-hidden="true" />
                </Link>
              ))}
            </div>
          ) : (
            <p className="empty-filter">Essayez un autre statut ou choisissez une autre année.</p>
          )}
        </motion.section>
      )}
    </AnimatePresence>
  );
}
