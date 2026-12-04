import { useRef, type KeyboardEvent } from "react";
import { motion } from "framer-motion";
import { RotateCcw } from "lucide-react";
import {
  achievements,
  filterByStatus,
  getRoomColor,
  museum,
  type StatusFilterValue,
} from "@/data/museum";
import { cssVars, useMuseum } from "./museum-context";
import { StatusFilter } from "./StatusFilter";

const YEARS = Array.from(
  { length: museum.end_year - museum.start_year + 1 },
  (_, index) => museum.start_year + index,
);
const MAJOR_YEARS = new Set([museum.start_year, 2030, 2035, 2040, museum.end_year]);
const plural = (count: number) => (count > 1 ? "s" : "");

export function Timeline({
  selectedYear,
  onSelect,
  statusFilter,
  onStatusFilterChange,
}: {
  selectedYear: number | null;
  onSelect: (year: number | null) => void;
  statusFilter: StatusFilterValue;
  onStatusFilterChange: (value: StatusFilterValue) => void;
}) {
  const { reducedMotion } = useMuseum();
  const buttonRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const visibleAchievements = filterByStatus(achievements, statusFilter);

  function moveFocus(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const direction = event.key === "ArrowLeft" ? -1 : 1;
    const nextIndex =
      event.key === "Home"
        ? 0
        : event.key === "End"
          ? YEARS.length - 1
          : (index + direction + YEARS.length) % YEARS.length;
    buttonRefs.current[nextIndex]?.focus();
  }

  return (
    <section className="timeline" aria-labelledby="timeline-title">
      <div className="timeline-heading">
        <div className="timeline-title-group">
          <p className="eyebrow">Frise du temps</p>
          <h2 id="timeline-title">
            {museum.start_year} <span aria-hidden="true">→</span>
            <span className="sr-only"> à </span> {museum.end_year}
          </h2>
        </div>
        <StatusFilter
          value={statusFilter}
          onChange={onStatusFilterChange}
          id="timeline-status-filter"
        />
        {selectedYear !== null && (
          <button
            type="button"
            className="icon-button timeline-reset"
            onClick={() => onSelect(null)}
            aria-label="Fermer le panneau de l’année"
          >
            <RotateCcw size={17} aria-hidden="true" />
          </button>
        )}
      </div>
      <div className="timeline-track-wrap">
        <div
          className="timeline-track"
          role="group"
          aria-label="Choisir une année. Utilisez les flèches gauche et droite, puis Entrée pour ouvrir."
        >
          {YEARS.map((year, index) => {
            const matches = visibleAchievements.filter((achievement) => achievement.year === year);
            const roomIds = [...new Set(matches.map((achievement) => achievement.room_id))];
            const firstRoomId = matches[0]?.room_id;
            const yearColor = firstRoomId ? getRoomColor(firstRoomId) : "#82d8e8";
            const tooltipId = `year-tooltip-${year}`;
            const selected = selectedYear === year;
            const label = `${year}, ${matches.length} réussite${plural(matches.length)}. Entrée pour ${selected ? "fermer" : "ouvrir"}.`;
            return (
              <button
                key={year}
                ref={(node) => {
                  buttonRefs.current[index] = node;
                }}
                type="button"
                data-year={year}
                className={`year-point ${MAJOR_YEARS.has(year) ? "is-major" : ""}`}
                style={cssVars({
                  "--year-color": yearColor,
                  "--dot-size": `${7 + Math.min(matches.length, 7) * 1.05}px`,
                })}
                aria-pressed={selected}
                aria-label={label}
                aria-describedby={tooltipId}
                onClick={() => onSelect(selected ? null : year)}
                onKeyDown={(event) => {
                  if (event.key === "Escape" && selectedYear !== null) {
                    event.preventDefault();
                    onSelect(null);
                  }
                  moveFocus(event, index);
                }}
              >
                {selected && (
                  <motion.span
                    className="year-selected-halo"
                    layoutId="selected-year-halo"
                    aria-hidden="true"
                    transition={{ duration: reducedMotion ? 0 : 0.22, ease: "easeOut" }}
                  />
                )}
                <span className="year-dot" aria-hidden="true" />
                <span className="year-segments" aria-hidden="true">
                  {roomIds.map((roomId) => (
                    <i key={roomId} style={{ backgroundColor: getRoomColor(roomId) }} />
                  ))}
                </span>
                <span className="year-label">{year}</span>
                <span className="year-tooltip" id={tooltipId} role="tooltip">
                  <strong>
                    {year} · {matches.length} réussite{plural(matches.length)}
                  </strong>
                  {matches.length ? (
                    <span>
                      {matches
                        .slice(0, 3)
                        .map((achievement) => achievement.title)
                        .join(" · ")}
                      {matches.length > 3 ? " …" : ""}
                    </span>
                  ) : (
                    <span>Aucune réussite pour ce filtre.</span>
                  )}
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </section>
  );
}
