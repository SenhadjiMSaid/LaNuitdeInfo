import { lazy, Suspense, useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { motion } from "framer-motion";
import { ArrowRight, Pause, Play, SkipForward } from "lucide-react";
import { museum } from "@/data/museum";
import { JOURNEY_DURATION, PHASES, journeyAt, type PlaybackState } from "@/three/journey";

// La scène 3D ne se charge que dans le navigateur, au moment où l'introduction s'affiche.
const ClockTunnel = lazy(() => import("@/three/ClockTunnel"));

const LINES = museum.recit.split("\n").filter(Boolean);

function TypewriterLine({
  children,
  length,
  index,
  reducedMotion,
}: {
  children: ReactNode;
  length: number;
  index: number;
  reducedMotion: boolean;
}) {
  return (
    <motion.p
      aria-hidden="true"
      initial={reducedMotion ? false : { clipPath: "inset(0 100% 0 0)", opacity: 0.4 }}
      animate={{ clipPath: "inset(0 0% 0 0)", opacity: 1 }}
      transition={{
        duration: reducedMotion ? 0 : Math.max(0.8, length * 0.022),
        delay: reducedMotion ? 0 : 0.4 + index * 1.25,
        ease: "linear",
      }}
    >
      {children}
    </motion.p>
  );
}

// Introduction : le visiteur traverse un tunnel de cadrans (les années de l'archive)
// avant d'arriver dans le hall.
export function TimePassage({
  reducedMotion,
  onDone,
}: {
  reducedMotion: boolean;
  onDone: () => void;
}) {
  const playback = useRef<PlaybackState>({
    seconds: 0,
    playing: !reducedMotion,
    reduced: reducedMotion,
  });
  const [seconds, setSeconds] = useState(0);
  const [playing, setPlaying] = useState(!reducedMotion);
  const [ready, setReady] = useState(false);
  const [entered, setEntered] = useState(false);
  const finished = useRef(false);
  const markReady = useCallback(() => setReady(true), []);

  const finish = useCallback(() => {
    if (finished.current) return;
    finished.current = true;
    onDone();
  }, [onDone]);

  useEffect(() => {
    playback.current.reduced = reducedMotion;
    if (reducedMotion) {
      playback.current.playing = false;
      setPlaying(false);
    }
  }, [reducedMotion]);

  useEffect(() => {
    const timer = window.setInterval(() => {
      const current = playback.current.seconds;
      setSeconds(current);
      if (current >= JOURNEY_DURATION) finish();
    }, 120);
    return () => window.clearInterval(timer);
  }, [finish]);

  // Le tunnel tourne doucement en attendant le visiteur, puis s'arrête sur le premier cadran.
  useEffect(() => {
    if (!ready || entered || reducedMotion) return;
    if (seconds >= 5) {
      playback.current.playing = false;
      setPlaying(false);
    }
  }, [seconds, ready, entered, reducedMotion]);

  const start = () => {
    if (reducedMotion) {
      finish();
      return;
    }
    setEntered(true);
    playback.current.playing = true;
    setPlaying(true);
  };
  const toggle = () => {
    playback.current.playing = !playback.current.playing;
    setPlaying(playback.current.playing);
  };

  const { phase, light, progress } = journeyAt(seconds, reducedMotion);

  return (
    <motion.main
      id="introduction"
      className="tp-root"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.6 }}
      aria-label="Introduction au Musée 2046"
    >
      <div className="tp-scene" aria-hidden="true">
        <Suspense fallback={null}>
          <ClockTunnel playback={playback} onReady={markReady} />
        </Suspense>
      </div>
      <div className="tp-shade" />

      <div className={`intro-copy tp-copy ${entered ? "is-traveling" : ""}`}>
        <div className="intro-coordinate">
          <span>TRANSMISSION 001</span>
          <span>ANNÉE {museum.perspective_year}</span>
        </div>
        <h1 className="sr-only">{museum.name}</h1>
        <p className="sr-only">{museum.recit}</p>
        <div className="intro-story">
          {LINES.map((line, index) => (
            <TypewriterLine
              key={index}
              length={line.length}
              index={index}
              reducedMotion={reducedMotion}
            >
              {line}
            </TypewriterLine>
          ))}
        </div>
        <motion.div
          className="intro-actions"
          initial={reducedMotion ? false : { opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: reducedMotion ? 0 : LINES.length * 1.15 + 0.6, duration: 0.4 }}
        >
          <button
            className="primary-button enter-button"
            type="button"
            onClick={start}
            disabled={entered}
          >
            <span>Traverser le temps</span>
            <ArrowRight size={20} aria-hidden="true" />
          </button>
          <button className="text-button" type="button" onClick={finish} disabled={entered}>
            Passer l’introduction
          </button>
        </motion.div>
      </div>

      <div className="moon-caption tp-caption" aria-live="polite">
        <span>0{phase + 1}</span>
        <p>
          {entered ? (PHASES[phase] ?? PHASES[0]).toUpperCase() : "LE PASSAGE DU TEMPS"}
          <br />
          {museum.start_year} → {museum.perspective_year}
        </p>
      </div>

      {entered && (
        <motion.div
          className="tp-hud glass-panel"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <button
            className="icon-button"
            type="button"
            onClick={toggle}
            aria-label={playing ? "Mettre le voyage en pause" : "Reprendre le voyage"}
            title={playing ? "Pause" : "Reprendre"}
          >
            {playing ? (
              <Pause size={16} aria-hidden="true" />
            ) : (
              <Play size={16} aria-hidden="true" />
            )}
          </button>
          <div
            className="tp-progress"
            role="progressbar"
            aria-label="Progression du voyage"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(progress * 100)}
          >
            <span style={{ transform: `scaleX(${progress})` }} />
          </div>
          <button className="text-button tp-skip" type="button" onClick={finish}>
            Arriver au musée <SkipForward size={14} aria-hidden="true" />
          </button>
        </motion.div>
      )}

      <div className="tp-wash" style={{ opacity: light }} />
    </motion.main>
  );
}
