import { lazy, Suspense, useCallback, useMemo, useRef, useState, type ReactNode } from "react";
import { useRouterState } from "@tanstack/react-router";
import { AnimatePresence } from "framer-motion";
import { useAccessibilityPrefs } from "@/hooks/use-accessibility-prefs";
import { AppHeader } from "./AppHeader";
import { MuseumContext, type MuseumContextValue } from "./museum-context";
import { LoadingScreen } from "./MuseumStates";
import { TimePassage } from "./TimePassage";
import { isReadingPage } from "@/lib/page-routes";

// La 3D ne se charge que dans le navigateur, et seulement en mode immersif.
const SceneCanvas = lazy(() => import("@/three/SceneCanvas"));

export function MuseumShell({ children }: { children: ReactNode }) {
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  const prefs = useAccessibilityPrefs();
  const sceneHtmlPortal = useRef<HTMLDivElement>(null);
  // L'introduction ne se joue qu'en arrivant directement sur le hall.
  const [introDone, setIntroDone] = useState(pathname !== "/");
  const finishIntro = useCallback(() => setIntroDone(true), []);

  const immersive = prefs.ready && !prefs.simpleMode;
  const showIntro = immersive && !introDone && pathname === "/";
  const expoActive = isReadingPage(pathname);

  const context = useMemo<MuseumContextValue>(
    () => ({
      ready: prefs.ready,
      simpleMode: prefs.simpleMode,
      reducedMotion: prefs.systemReduced,
    }),
    [prefs.ready, prefs.simpleMode, prefs.systemReduced],
  );

  return (
    <MuseumContext.Provider value={context}>
      <div
        className={`museum-shell ${immersive ? "is-immersive" : "is-simple"} ${expoActive ? "is-expo" : ""}`}
      >
        <a className="skip-link" href={showIntro ? "#introduction" : "#contenu"}>
          Aller au contenu
        </a>
        <AppHeader prefs={prefs} />

        {immersive && !showIntro && (
          <Suspense
            fallback={
              <div className="scene-layer">
                <div className="scene-fallback" aria-hidden="true">
                  <span />
                </div>
              </div>
            }
          >
            <SceneCanvas reducedMotion={prefs.systemReduced} htmlPortal={sceneHtmlPortal} />
          </Suspense>
        )}

        <div
          ref={sceneHtmlPortal}
          className={`scene-html-layer ${expoActive || !immersive ? "scene-is-hidden" : ""}`}
          inert={expoActive}
          aria-hidden={expoActive ? "true" : undefined}
        />

        <AnimatePresence>
          {showIntro && (
            <TimePassage
              key="introduction"
              reducedMotion={prefs.systemReduced}
              onDone={finishIntro}
            />
          )}
        </AnimatePresence>

        {/* Les pages restent montées sous l'introduction, simplement masquées. */}
        <div className="museum-content" hidden={showIntro}>
          {children}
        </div>

        {!prefs.ready && <LoadingScreen />}
        <noscript>
          <style>{".loading-screen{display:none}"}</style>
        </noscript>
        <div className="sr-only" role="status" aria-live="polite">
          {prefs.ready
            ? prefs.simpleMode
              ? "Mode simple activé. La scène 3D est désactivée."
              : "Mode immersif activé."
            : ""}
        </div>
      </div>
    </MuseumContext.Provider>
  );
}
