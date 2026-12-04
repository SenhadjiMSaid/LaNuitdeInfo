import rawData from "./expositions.json";

export type RealityStatus = "existing" | "in_development" | "future_scenario";
export type StatusFilterValue = "all" | RealityStatus;
export type StatusSearch = { statut?: RealityStatus };

export interface Museum {
  name: string;
  recit: string;
  perspective_year: number;
  start_year: number;
  end_year: number;
  description: string;
  disclaimer: string;
}

export interface Domain {
  id: string;
  name: string;
}

export interface Room {
  id: string;
  name: string;
  description: string;
  order: number;
  couleur: string;
}

export interface Achievement {
  id: string;
  title: string;
  year: number;
  domain: string;
  room_id: string;
  problem: string;
  description: string;
  solution: string;
  impact: string;
  real_world_inspiration: string;
  reality_status: RealityStatus;
  historical_perspective: string;
  tags: string[];
  sources: string[];
  image: string;
  image_alt: string;
}

export const REALITY_STATUSES: Record<RealityStatus, { label: string; className: string }> = {
  existing: { label: "Réalité 2026", className: "status-existing" },
  in_development: { label: "En développement", className: "status-development" },
  future_scenario: { label: "Scénario imaginé", className: "status-future" },
};

const DEFAULT_ROOM_COLOR = "#82b7ff";

const ROOM_COLORS: Record<string, string> = {
  "room-health": "#ff8fa3",
  "room-minds": "#c7a0ff",
  "room-daily": "#f2a65a",
  "room-planet": "#80d8a4",
  "room-power": "#ffd166",
  "room-cities": "#82b7ff",
  "room-cosmos": "#a9b7ff",
  "room-ocean": "#62d6e8",
};

export function getRoomColor(roomId: string): string {
  return ROOM_COLORS[roomId] ?? DEFAULT_ROOM_COLOR;
}

// Les illustrations sont hébergées à part : chaque fichier « ach-XXX.webp.asset.json » donne son adresse.
const imagePointers = import.meta.glob<{ url: string }>("../assets/achievements/*.asset.json", {
  eager: true,
  import: "default",
});

const IMAGE_BY_ID: Record<string, string> = {};
for (const [path, pointer] of Object.entries(imagePointers)) {
  const id = /(ach-\d+)\.webp\.asset\.json$/.exec(path)?.[1];
  if (id) IMAGE_BY_ID[id] = pointer.url;
}

type RawAchievement = Omit<
  Achievement,
  "image" | "image_alt" | "reality_status" | "sources" | "tags"
> & {
  image?: string;
  image_alt?: string;
  reality_status: string;
  sources?: string[];
  tags?: string[];
};

function toStatus(value: string): RealityStatus {
  return value in REALITY_STATUSES ? (value as RealityStatus) : "future_scenario";
}

/** Shape of `expositions.json`, and of the backend's GET /api/mcp/exhibition/ (same format). */
export interface MuseumData {
  museum: Museum;
  domains: Domain[];
  rooms: Omit<Room, "couleur">[];
  achievements: RawAchievement[];
}

const raw = rawData as unknown as MuseumData;

export const museum: Museum = raw.museum;

// Live bindings: the static file first, then replaced by the backend's live museum
// (approved proposals and corrections) once `applyLiveMuseum` has run in the browser.
export let domains: Domain[] = raw.domains;
export let rooms: Room[] = toRooms(raw.rooms);
export let achievements: Achievement[] = toAchievements(raw.achievements);

function toRooms(list: MuseumData["rooms"]): Room[] {
  return [...list]
    .sort((a, b) => a.order - b.order)
    .map((room) => ({ ...room, couleur: getRoomColor(room.id) }));
}

function toAchievements(list: RawAchievement[]): Achievement[] {
  return [...list]
    .sort((a, b) => a.year - b.year || a.id.localeCompare(b.id))
    .map((item) => ({
      id: item.id,
      title: item.title,
      year: item.year,
      domain: item.domain,
      room_id: item.room_id,
      problem: item.problem,
      description: item.description,
      solution: item.solution,
      impact: item.impact,
      real_world_inspiration: item.real_world_inspiration,
      reality_status: toStatus(item.reality_status),
      historical_perspective: item.historical_perspective,
      tags: item.tags ?? [],
      sources: item.sources ?? [],
      // The files are in public/images/achievements (served by any host); Lovable's copy as a fallback.
      image: item.image || IMAGE_BY_ID[item.id] || "",
      image_alt: item.image_alt ?? "",
    }));
}

// --- Live museum ------------------------------------------------------------------------

export type LiveState = "static" | "live" | "offline";
let liveState: LiveState = "static";
let version = 0;
const listeners = new Set<() => void>();

/** Replaces the static content with the backend's (same JSON shape) and re-renders subscribers. */
export function applyLiveMuseum(data: MuseumData | null): void {
  if (data && Array.isArray(data.achievements) && data.achievements.length > 0) {
    if (Array.isArray(data.domains) && data.domains.length) domains = data.domains;
    if (Array.isArray(data.rooms) && data.rooms.length) rooms = toRooms(data.rooms);
    achievements = toAchievements(data.achievements);
    liveState = "live";
  } else {
    liveState = "offline";
  }
  version += 1;
  listeners.forEach((listener) => listener());
}

export function subscribeMuseum(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function getMuseumVersion(): number {
  return version;
}

/** "static" while the live museum is loading, then "live" or "offline" (static file kept). */
export function getLiveState(): LiveState {
  return liveState;
}

export function getRoom(id: string): Room | undefined {
  return rooms.find((room) => room.id === id);
}

export function getAchievement(id: string): Achievement | undefined {
  return achievements.find((item) => item.id === id);
}

export function getDomainName(id: string): string {
  return domains.find((domain) => domain.id === id)?.name ?? id;
}

export function parseStatus(value: unknown): RealityStatus | undefined {
  return typeof value === "string" && value in REALITY_STATUSES
    ? (value as RealityStatus)
    : undefined;
}

export function validateStatusSearch(search: Record<string, unknown>): StatusSearch {
  const statut = parseStatus(search["statut"]);
  return statut ? { statut } : {};
}

export function toStatusSearch(value: StatusFilterValue): StatusSearch {
  return value === "all" ? {} : { statut: value };
}

export function filterByStatus(list: Achievement[], filter: StatusFilterValue): Achievement[] {
  return filter === "all" ? list : list.filter((item) => item.reality_status === filter);
}

export function achievementsOfRoom(roomId: string): Achievement[] {
  return achievements.filter((item) => item.room_id === roomId);
}
