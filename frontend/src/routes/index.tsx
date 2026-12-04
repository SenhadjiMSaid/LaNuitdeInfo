import { createFileRoute, Link, useNavigate } from '@tanstack/react-router';
import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react';
import { ArrowRight, Pause, Play, RotateCcw, SkipForward, Maximize, Minimize, PenLine } from 'lucide-react';
import { gsap } from 'gsap';
import { Button } from '@/components/ui/button';
import { EndingComposer } from '@/components/time-passage/EndingComposer';
import { journeyAt, PHASES, JOURNEY_DURATION } from '@/components/time-passage/journey';
import type { Playback } from '@/components/time-passage/ClockTunnel';

const ClockTunnel = lazy(() => import('@/components/time-passage/ClockTunnel'));
export const Route = createFileRoute('/')({
  ssr: false,
  head: () => ({ meta: [
    { title: 'Traveling Through Time — The Passage' },
    { name: 'description', content: 'An immersive cinematic journey through an infinite antique clock tunnel, from the depths of the cosmos into the present.' },
    { property: 'og:title', content: 'Traveling Through Time — The Passage' },
    { property: 'og:description', content: 'Step into an astronomical clock and travel through the depths of time.' },
    { property: 'og:type', content: 'website' },
    { name: 'twitter:card', content: 'summary_large_image' },
  ] }),
  component: TimePassage,
});
function TimePassage() {
  const navigate = useNavigate();
  const playback = useRef<Playback>({ seconds: 0, playing: true, reduced: false });
  const [seconds, setSeconds] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [ready, setReady] = useState(false);
  const [entered, setEntered] = useState(false);
  const [reduced, setReduced] = useState(false);
  const [complete, setComplete] = useState(false);
  const [fullscreen, setFullscreen] = useState(false);
  const [composerOpen, setComposerOpen] = useState(false);
  const [endingMessage, setEndingMessage] = useState<string | null>(null);
  const wash = useRef<HTMLDivElement>(null);
  const wrapper = useRef<HTMLElement>(null);
  const markReady = useCallback(() => setReady(true), []);
  const closeComposer = useCallback(() => setComposerOpen(false), []);
  useEffect(() => {
    if (!import.meta.env.DEV) return;
    const debug = { seek: (time: number) => { playback.current.seconds = Math.min(JOURNEY_DURATION, Math.max(0, time)); } };
    Object.assign(window, { __timePassage: debug });
    return () => { Reflect.deleteProperty(window, '__timePassage'); };
  }, []);
  useEffect(() => {
    const query = window.matchMedia('(prefers-reduced-motion: reduce)');
    const update = () => { playback.current.reduced = query.matches; playback.current.playing = !query.matches; setReduced(query.matches); setPlaying(!query.matches); };
    update(); query.addEventListener('change', update);
    const visibility = () => { if (document.hidden) { playback.current.playing = false; setPlaying(false); } };
    const onFull = () => setFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener('visibilitychange', visibility); document.addEventListener('fullscreenchange', onFull);
    return () => { query.removeEventListener('change', update); document.removeEventListener('visibilitychange', visibility); document.removeEventListener('fullscreenchange', onFull); };
  }, []);
  useEffect(() => {
    const timer = window.setInterval(() => {
      const s = playback.current.seconds;
      setSeconds(s);
      if (s >= JOURNEY_DURATION) { playback.current.playing = false; setPlaying(false); setComplete(true); }
    }, 120);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => {
    const element = wash.current;
    if (!element) return;
    gsap.set(element, { opacity: complete || reduced ? 0 : journeyAt(seconds).light });
  }, [seconds, complete, reduced]);
  useEffect(() => {
    if (complete && !endingMessage && !composerOpen) void navigate({ to: '/museum' });
  }, [complete, endingMessage, composerOpen, navigate]);
  useEffect(() => {
    if (!ready || entered || reduced) return;
    // Hold the reveal until the visitor enters, without running the entire introduction unattended.
    if (seconds >= 6) { playback.current.playing = false; setPlaying(false); }
  }, [seconds, ready, entered, reduced]);
  const start = () => { setEntered(true); playback.current.playing = !reduced; setPlaying(!reduced); if (reduced) setComplete(true); };
  const replay = () => { playback.current.seconds = 0; playback.current.playing = !reduced; setSeconds(0); setComplete(false); setEntered(false); setPlaying(!reduced); };
  const toggle = () => { playback.current.playing = !playback.current.playing; setPlaying(playback.current.playing); setEntered(true); };
  const skip = () => { playback.current.seconds = 38; playback.current.playing = false; setSeconds(38); setPlaying(false); setComplete(true); };
  const openComposer = () => { playback.current.playing = false; setPlaying(false); setComposerOpen(true); };
  const revealEnding = (message: string) => {
    setEndingMessage(message);
    playback.current.seconds = JOURNEY_DURATION;
    playback.current.playing = false;
    setSeconds(JOURNEY_DURATION);
    setPlaying(false);
    setEntered(true);
    setComplete(true);
    setComposerOpen(false);
  };
  const toggleFullscreen = async () => {
    try { if (document.fullscreenElement) await document.exitFullscreen(); else await wrapper.current?.requestFullscreen(); } catch { setFullscreen(false); }
  };
  const phase = journeyAt(seconds).phase;
  return <main ref={wrapper} className="passage" data-scene-ready={ready ? '' : undefined}>
    <div className="passage-scene" onContextMenu={e => e.preventDefault()}>
      <Suspense fallback={<div className="loading-mark">The passage opens…</div>}>
        <ClockTunnel playback={playback} onReady={markReady} />
      </Suspense>
      {!ready && <div className="loading-mark">The passage opens…</div>}
    </div>
    <div className="passage-shade" />
    <header className="passage-header">
      <div className="wordmark"><span className="wordmark-symbol">Ⅲ</span><div><div className="wordmark-title">THE PASSAGE</div><div className="wordmark-subtitle">BEYOND THE HANDS OF TIME</div></div></div>
      <Button variant="ghost" className="staff-open" onClick={openComposer}><PenLine /><span>Museum staff</span><span className="staff-open-action">Write an ending</span></Button>
    </header>
    <section className={`passage-copy ${entered ? 'is-traveling' : ''}`}>
      <div className="eyebrow">Chapter III · A passage through history</div>
      <h1 className="passage-title">Traveling<br />through <em>time.</em></h1>
      <p className="passage-description">Beyond the ticking hands, a world awaits.<br />Leave the present. Follow the light.</p>
      <Button variant="outline" className="passage-button" onClick={start} disabled={!ready}>Enter the passage <ArrowRight /></Button>
    </section>
    <footer className="passage-footer">
      <div className="journey-track" aria-label="Journey phases">{PHASES.map((label, i) => <div key={label} className={`phase ${i === phase ? 'active' : ''}`} aria-current={i === phase ? 'step' : undefined}><span className="phase-number">0{i + 1}</span><span>{label}</span></div>)}</div>
      <div className="footer-bottom">
        <div className="scene-note"><span /> {reduced ? 'A still moment in time' : 'Past. Present. Infinite.'}</div>
        <div className="playback"><span className="elapsed">{String(Math.floor(seconds)).padStart(2, '0')} / 38</span>
          {!reduced && <Button variant="ghost" className="passage-icon" size="icon" onClick={toggle} aria-label={playing ? 'Pause journey' : 'Resume journey'} title={playing ? 'Pause journey' : 'Resume journey'}>{playing ? <Pause /> : <Play />}</Button>}
          <Button variant="ghost" className="passage-icon" size="icon" onClick={toggleFullscreen} aria-label={fullscreen ? 'Exit fullscreen' : 'Fullscreen'} title={fullscreen ? 'Exit fullscreen' : 'Fullscreen'}>{fullscreen ? <Minimize /> : <Maximize />}</Button>
          <Button variant="ghost" className="skip-button" onClick={skip}>Skip intro <SkipForward /></Button>
        </div>
      </div>
    </footer>
    <div ref={wash} className="light-wash" />
    {complete && <section className="arrival" aria-live="polite">
      <div className="eyebrow">{endingMessage ? 'Your museum · The arrival' : 'The arrival'}</div>
      <h2 className={endingMessage ? 'is-personalized' : ''}>{endingMessage ?? 'The present awaits.'}</h2>
      <div className="arrival-actions">
        <Button variant="outline" className="passage-button" asChild><Link to="/museum">Enter the museum <ArrowRight /></Link></Button>
        <Button variant="outline" className="passage-button" onClick={replay}><RotateCcw /> Journey again</Button>
        <Button variant="ghost" className="ending-edit" onClick={openComposer}><PenLine /> {endingMessage ? 'Write another ending' : 'Write an ending'}</Button>
      </div>
    </section>}
    <EndingComposer open={composerOpen} onClose={closeComposer} onGenerated={revealEnding} />
  </main>;
}
