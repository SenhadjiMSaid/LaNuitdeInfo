import { createContext, useContext, type CSSProperties } from "react";
import type { MotionStyle } from "framer-motion";

export interface MuseumContextValue {
  /** Faux tant que les préférences du visiteur ne sont pas connues. */
  ready: boolean;
  simpleMode: boolean;
  reducedMotion: boolean;
}

export const MuseumContext = createContext<MuseumContextValue>({
  ready: false,
  simpleMode: true,
  reducedMotion: false,
});

export function useMuseum(): MuseumContextValue {
  return useContext(MuseumContext);
}

type CssVars = Record<`--${string}`, string>;

export function cssVars(vars: CssVars): CSSProperties {
  return vars as unknown as CSSProperties;
}

export function motionVars(vars: CssVars): MotionStyle {
  return vars as unknown as MotionStyle;
}

/** Apparition douce des pages ; aucune animation tant que la page vient du serveur. */
export function usePageMotion() {
  const { ready, reducedMotion } = useMuseum();
  return {
    initial: ready ? { opacity: 0, scale: 0.99 } : false,
    animate: { opacity: 1, scale: 1 },
    transition: { duration: reducedMotion ? 0 : 0.24 },
  } as const;
}
