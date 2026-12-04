// The visits and quizzes this browser has opened, so the site can link back to them.
// Kept only in localStorage: the server never lists anyone's visits.

export type TourKind = "visite" | "quiz";

export interface SavedTour {
  kind: TourKind;
  id: string;
  title: string;
  /** Edit key, when the visit was opened with its private edit link. */
  cle?: string;
  savedAt: number;
}

const KEY = "musee-2046-parcours";
const MAX = 20;

export function readTours(): SavedTour[] {
  if (typeof window === "undefined") return [];
  try {
    const value: unknown = JSON.parse(window.localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(value)
      ? value.filter(
          (item): item is SavedTour =>
            Boolean(item) &&
            (item.kind === "visite" || item.kind === "quiz") &&
            typeof item.id === "string" &&
            typeof item.title === "string",
        )
      : [];
  } catch {
    return [];
  }
}

function write(list: SavedTour[]) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(list.slice(0, MAX)));
    window.dispatchEvent(new Event("musee-parcours"));
  } catch {
    /* private mode: nothing remembered */
  }
}

export function rememberTour(tour: Omit<SavedTour, "savedAt">): void {
  const previous = readTours().find((item) => item.kind === tour.kind && item.id === tour.id);
  const cle = tour.cle ?? previous?.cle;
  const others = readTours().filter((item) => !(item.kind === tour.kind && item.id === tour.id));
  write([{ ...tour, ...(cle ? { cle } : {}), savedAt: Date.now() }, ...others]);
}

export function forgetTour(kind: TourKind, id: string): void {
  write(readTours().filter((item) => !(item.kind === kind && item.id === id)));
}

export function findTour(kind: TourKind, id: string): SavedTour | undefined {
  return readTours().find((item) => item.kind === kind && item.id === id);
}
