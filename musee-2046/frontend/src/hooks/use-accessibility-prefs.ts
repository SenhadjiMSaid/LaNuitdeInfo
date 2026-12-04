import { useCallback, useEffect, useState } from "react";

const MODE_KEY = "musee-2046-mode-simple";
const TEXT_KEY = "musee-2046-grand-texte";

function readPreference(key: string): boolean | null {
  try {
    const value = window.localStorage.getItem(key);
    return value === null ? null : value === "true";
  } catch {
    return null;
  }
}

function savePreference(key: string, value: boolean) {
  try {
    window.localStorage.setItem(key, String(value));
  } catch {
    // La préférence reste valable pour cette visite si le stockage est indisponible.
  }
}

function detectWebGL(): boolean {
  try {
    const canvas = document.createElement("canvas");
    const context = canvas.getContext("webgl2") ?? canvas.getContext("webgl");
    if (!context) return false;
    context.getExtension("WEBGL_lose_context")?.loseContext();
    return true;
  } catch {
    return false;
  }
}

interface PrefsState {
  simpleMode: boolean;
  largeText: boolean;
  systemReduced: boolean;
  webglAvailable: boolean;
}

export interface AccessibilityPrefs extends PrefsState {
  /** Faux tant que le navigateur n'a pas lu les préférences (rendu serveur compris). */
  ready: boolean;
  setSimpleMode: (value: boolean) => void;
  setLargeText: (value: boolean) => void;
}

// Avant lecture des préférences, le musée s'affiche en mode simple : tout le contenu est en HTML.
const INITIAL: PrefsState = {
  simpleMode: true,
  largeText: false,
  systemReduced: false,
  webglAvailable: true,
};

export function useAccessibilityPrefs(): AccessibilityPrefs {
  const [state, setState] = useState<PrefsState | null>(null);

  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const webglAvailable = detectWebGL();
    setState({
      // Sans WebGL, la 3D ne peut pas s'afficher : le mode simple est alors obligatoire.
      simpleMode: !webglAvailable || (readPreference(MODE_KEY) ?? query.matches),
      largeText: readPreference(TEXT_KEY) ?? false,
      systemReduced: query.matches,
      webglAvailable,
    });
    const onChange = (event: MediaQueryListEvent) => {
      setState((current) =>
        current
          ? {
              ...current,
              systemReduced: event.matches,
              simpleMode: event.matches ? true : current.simpleMode,
            }
          : current,
      );
      if (event.matches) savePreference(MODE_KEY, true);
    };
    query.addEventListener("change", onChange);
    return () => query.removeEventListener("change", onChange);
  }, []);

  const largeText = state?.largeText ?? false;
  useEffect(() => {
    document.documentElement.classList.toggle("large-text", largeText);
  }, [largeText]);

  const setSimpleMode = useCallback((value: boolean) => {
    setState((current) => {
      if (!current) return current;
      return { ...current, simpleMode: current.webglAvailable ? value : true };
    });
    savePreference(MODE_KEY, value);
  }, []);

  const setLargeText = useCallback((value: boolean) => {
    setState((current) => (current ? { ...current, largeText: value } : current));
    savePreference(TEXT_KEY, value);
  }, []);

  return { ...(state ?? INITIAL), ready: state !== null, setSimpleMode, setLargeText };
}
