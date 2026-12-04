export const JOURNEY_DURATION = 38;
export const PHASES = ['The reveal', 'Into the spiral', 'Time distortion', 'The arrival'] as const;
export function journeyAt(seconds: number, reducedMotion = false) {
  const progress = Math.max(0, Math.min(1, seconds / JOURNEY_DURATION));
  const phase = progress < 0.2 ? 0 : progress < 0.5 ? 1 : progress < 0.85 ? 2 : 3;
  const travel = reducedMotion ? 0 : 110 * progress * progress;
  const light = reducedMotion ? 0 : Math.max(0, (progress - 0.88) / 0.12);
  return { progress, phase, travel, light, complete: progress >= 1 };
}
