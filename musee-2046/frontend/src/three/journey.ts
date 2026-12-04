// Déroulé du voyage d'introduction, partagé entre l'interface et la scène 3D.
export const JOURNEY_DURATION = 38;
export const PHASES = [
  "Le dévoilement",
  "Dans la spirale",
  "Distorsion du temps",
  "L’arrivée",
] as const;

export interface PlaybackState {
  seconds: number;
  playing: boolean;
  reduced: boolean;
}

export function journeyAt(seconds: number, reducedMotion = false) {
  const progress = Math.max(0, Math.min(1, seconds / JOURNEY_DURATION));
  const phase = progress < 0.2 ? 0 : progress < 0.5 ? 1 : progress < 0.85 ? 2 : 3;
  const light = reducedMotion ? 0 : Math.max(0, (progress - 0.88) / 0.12);
  return { progress, phase, light, complete: progress >= 1 };
}
