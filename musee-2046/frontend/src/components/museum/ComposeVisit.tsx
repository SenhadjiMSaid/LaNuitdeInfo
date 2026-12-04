import { useMutation } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { ArrowRight, Check } from "lucide-react";
import { useState, type FormEvent } from "react";
import { domains } from "@/data/museum";
import { useMuseumData } from "@/hooks/use-live-museum";
import { createVisit } from "@/lib/api";
import { AUDIENCES } from "./TourParts";

const DURATIONS = [15, 30, 45, 60, 90];
const LEVELS: Record<string, string> = {
  beginner: "Découverte",
  intermediate: "Curieux",
  advanced: "Connaisseur",
};

/**
 * "Composer ma visite": the visitor picks time, audience and subjects; the museum's planner
 * (the same one the MCP tool uses) chooses and orders the stops. Opens the new visit in edit mode.
 */
export function ComposeVisit() {
  useMuseumData();
  const navigate = useNavigate();
  const [minutes, setMinutes] = useState(45);
  const [audience, setAudience] = useState("families");
  const [level, setLevel] = useState("beginner");
  const [chosen, setChosen] = useState<string[]>([]);
  const [topic, setTopic] = useState("");
  const [realOnly, setRealOnly] = useState(false);

  const create = useMutation({
    mutationFn: () =>
      createVisit({
        available_minutes: minutes,
        audience,
        knowledge_level: level,
        preferred_domains: chosen,
        interests: topic
          .split(",")
          .map((item) => item.trim())
          .filter((item) => item.length >= 2)
          .slice(0, 10),
        ...(realOnly ? { reality_statuses: ["existing"] } : {}),
      }),
    onSuccess: ({ visit }) =>
      void navigate({
        to: "/visite/$id",
        params: { id: visit.id },
        search: { cle: visit.edit_key },
      }),
  });

  const toggle = (id: string) =>
    setChosen((list) => (list.includes(id) ? list.filter((item) => item !== id) : [...list, id]));

  const submit = (event: FormEvent) => {
    event.preventDefault();
    create.mutate();
  };

  return (
    <form className="compose-visit" onSubmit={submit} aria-labelledby="compose-title">
      <div className="compose-heading">
        <p className="eyebrow">Visite sur mesure</p>
        <h2 id="compose-title">Composer ma visite</h2>
        <p>Choisissez votre temps et vos sujets : le musée compose un parcours, salle par salle.</p>
      </div>

      <fieldset>
        <legend>Combien de temps avez-vous ?</legend>
        <div className="compose-chips">
          {DURATIONS.map((value) => (
            <label key={value} className={`compose-chip ${minutes === value ? "is-on" : ""}`}>
              <input
                type="radio"
                name="minutes"
                value={value}
                checked={minutes === value}
                onChange={() => setMinutes(value)}
              />
              {value} min
            </label>
          ))}
        </div>
      </fieldset>

      <div className="compose-row">
        <label className="compose-field">
          Pour qui ?
          <select value={audience} onChange={(event) => setAudience(event.target.value)}>
            {Object.entries(AUDIENCES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="compose-field">
          Votre niveau
          <select value={level} onChange={(event) => setLevel(event.target.value)}>
            {Object.entries(LEVELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>

      <fieldset>
        <legend>Vos domaines préférés (facultatif)</legend>
        <div className="compose-chips">
          {domains.map((domain) => {
            const on = chosen.includes(domain.id);
            return (
              <label key={domain.id} className={`compose-chip ${on ? "is-on" : ""}`}>
                <input type="checkbox" checked={on} onChange={() => toggle(domain.id)} />
                {on && <Check size={14} aria-hidden="true" />}
                {domain.name}
              </label>
            );
          })}
        </div>
      </fieldset>

      <label className="compose-field">
        Un sujet en particulier ? (facultatif, séparés par des virgules)
        <input
          value={topic}
          maxLength={200}
          placeholder="Ex. : lune, océan, cancer"
          onChange={(event) => setTopic(event.target.value)}
        />
      </label>

      <label className="compose-check">
        <input
          type="checkbox"
          checked={realOnly}
          onChange={(event) => setRealOnly(event.target.checked)}
        />
        Seulement les réussites réelles de 2026 (sans scénarios imaginés)
      </label>

      {create.isError && (
        <p className="tour-error-text" role="alert">
          {(create.error as Error).message}
        </p>
      )}
      <button className="primary-button" type="submit" disabled={create.isPending}>
        {create.isPending ? "Composition…" : "Composer ma visite"}
        <ArrowRight size={18} aria-hidden="true" />
      </button>
    </form>
  );
}
