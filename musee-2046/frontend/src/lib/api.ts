import type { MuseumData } from "@/data/museum";

// Client for the Musée 2046 API (backend/MCP). VITE_API_URL overrides the address; by default
// the local Django in development, the hosted backend in a production build.
const LOCAL_API = "http://127.0.0.1:8000/api/mcp";
const HOSTED_API = "https://musee2046-mcp.onrender.com/api/mcp";
export const API: string = (
  (import.meta.env["VITE_API_URL"] as string | undefined) ||
  (import.meta.env.DEV ? LOCAL_API : HOSTED_API)
).replace(/\/+$/, "");

export type RealityStatus = "existing" | "in_development" | "future_scenario" | string;

/** An achievement card as the API returns it (visits, activities). */
export interface ApiAchievement {
  id: string;
  title: string;
  year: number;
  domain: { id: string; name: string };
  room: { id: string; name: string; order?: number };
  reality_status: RealityStatus;
  reality_label: string;
  is_imagined: boolean;
  tags: string[];
  summary: string;
  image_url: string | null;
  image_alt: string;
}

export interface Stop {
  id: number;
  position: number;
  duration_minutes: number;
  reason: string;
  note: string;
  achievement: ApiAchievement;
}

export interface Visit {
  id?: string;
  title: string;
  audience: string;
  available_minutes: number;
  total_minutes: number;
  interests: string[];
  stops: Stop[];
}

export interface Question {
  id: number;
  kind: "single_choice" | "multiple_choice" | "true_false";
  prompt: string;
  choices: string[];
  achievement_title: string;
  source_urls: string[];
}

export interface Activity {
  title: string;
  difficulty: string;
  audience: string;
  learning_objectives: string[];
  achievements: ApiAchievement[];
  includes_imagined_content: boolean;
  questions: Question[];
}

export interface SubmitResult {
  score: number;
  max_score: number;
  percent: number;
  results: {
    question_id: number;
    correct: boolean;
    correct_choices: number[];
    explanation: string;
    achievement_id?: string;
  }[];
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(
  path: string,
  init: { method?: string; body?: unknown; editKey?: string; timeoutMs?: number } = {},
): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (init.body !== undefined) headers["Content-Type"] = "application/json";
  if (init.editKey) headers["X-Edit-Key"] = init.editKey;
  let res: Response;
  try {
    res = await fetch(`${API}${path}`, {
      method: init.method ?? "GET",
      headers,
      // The free host sleeps when idle: the first request can take up to a minute.
      signal: AbortSignal.timeout(init.timeoutMs ?? 75_000),
      ...(init.body !== undefined ? { body: JSON.stringify(init.body) } : {}),
    });
  } catch {
    throw new ApiError(0, "Le serveur du musée ne répond pas.");
  }
  if (!res.ok) {
    // The API answers {"error": "...", "fields": {"field": ["..."]}}: show its own explanation when there is one.
    let detail = "";
    try {
      const body = (await res.json()) as { error?: string; fields?: Record<string, string[]> };
      const fieldMessages = Object.values(body.fields ?? {}).flat();
      detail = fieldMessages.length ? fieldMessages.join(" ") : (body.error ?? "");
    } catch {
      /* not JSON */
    }
    throw new ApiError(
      res.status,
      detail ? `Erreur du musée (${res.status}) : ${detail}` : `Erreur du musée (${res.status}).`,
    );
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

const enc = encodeURIComponent;

/** The whole published museum, in the format of src/data/expositions.json. */
export const getExhibition = () => request<MuseumData>(`/exhibition/`);

export const getVisit = (id: string) => request<{ visit: Visit }>(`/visits/${enc(id)}/`);
/** Preferences of the website's "Composer ma visite" form (same planner as the MCP tool). */
export interface VisitRequest {
  available_minutes: number;
  audience: string;
  knowledge_level?: string;
  interests?: string[];
  preferred_domains?: string[];
  reality_statuses?: string[];
}
export const createVisit = (body: VisitRequest) =>
  request<{ visit: Visit & { id: string; edit_key: string } }>(`/visits/`, {
    method: "POST",
    body,
  });
export const patchVisit = (id: string, editKey: string, body: { title: string }) =>
  request<unknown>(`/visits/${enc(id)}/`, { method: "PATCH", body, editKey });
export const patchStop = (
  id: string,
  stopId: number,
  editKey: string,
  body: { duration_minutes?: number; note?: string },
) => request<unknown>(`/visits/${enc(id)}/stops/${stopId}/`, { method: "PATCH", body, editKey });
export const deleteStop = (id: string, stopId: number, editKey: string) =>
  request<unknown>(`/visits/${enc(id)}/stops/${stopId}/`, { method: "DELETE", editKey });
export const reorderStops = (id: string, editKey: string, stopIds: number[]) =>
  request<unknown>(`/visits/${enc(id)}/reorder/`, {
    method: "POST",
    body: { stop_ids: stopIds },
    editKey,
  });
export const getActivity = (id: string) =>
  request<{ activity: Activity }>(`/activities/${enc(id)}/`);
export const submitActivity = (
  id: string,
  answers: { question_id: number; selected: number[] }[],
) => request<SubmitResult>(`/activities/${enc(id)}/submit/`, { method: "POST", body: { answers } });

/** Move an item one place up (-1) or down (+1); returns the new id order. */
export function moveId(ids: number[], id: number, dir: -1 | 1): number[] {
  const i = ids.indexOf(id);
  const j = i + dir;
  if (i < 0 || j < 0 || j >= ids.length) return ids;
  const out = [...ids];
  out[i] = ids[j]!;
  out[j] = id;
  return out;
}
