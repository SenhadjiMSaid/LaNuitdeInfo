import { describe, expect, it } from "vitest";
import {
  achievements,
  achievementsOfRoom,
  domains,
  filterByStatus,
  museum,
  rooms,
  toStatusSearch,
  validateStatusSearch,
} from "@/data/museum";

describe("contenu du musée", () => {
  it("rattache chaque réussite à une salle, un domaine et une année de l'archive", () => {
    const roomIds = new Set(rooms.map((room) => room.id));
    const domainIds = new Set(domains.map((domain) => domain.id));
    for (const achievement of achievements) {
      expect(roomIds.has(achievement.room_id), achievement.id).toBe(true);
      expect(domainIds.has(achievement.domain), achievement.id).toBe(true);
      expect(achievement.year).toBeGreaterThanOrEqual(museum.start_year);
      expect(achievement.year).toBeLessThanOrEqual(museum.end_year);
    }
    expect(new Set(achievements.map((item) => item.id)).size).toBe(achievements.length);
  });

  it("n'a aucune salle vide", () => {
    for (const room of rooms)
      expect(achievementsOfRoom(room.id).length, room.id).toBeGreaterThan(0);
  });
});

describe("filtre par statut", () => {
  it("ne garde que les réussites du statut choisi", () => {
    const existing = filterByStatus(achievements, "existing");
    expect(existing.length).toBeGreaterThan(0);
    expect(existing.every((item) => item.reality_status === "existing")).toBe(true);
    expect(filterByStatus(achievements, "all")).toHaveLength(achievements.length);
  });

  it("ignore un statut inconnu dans l'adresse de la page", () => {
    expect(validateStatusSearch({ statut: "n-importe-quoi" })).toEqual({});
    expect(validateStatusSearch({ statut: "in_development" })).toEqual({
      statut: "in_development",
    });
    expect(toStatusSearch("all")).toEqual({});
  });
});
