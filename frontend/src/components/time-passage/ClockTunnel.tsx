import { useEffect, useMemo, useRef, useState, type MutableRefObject } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Environment, Lightformer } from '@react-three/drei';
import * as THREE from 'three';
import { gsap } from 'gsap';
import { journeyAt } from './journey';

type Palette = Record<'background' | 'primary' | 'metal' | 'metal-dark' | 'starlight' | 'nebula' | 'light-core', string>;
export type Playback = { seconds: number; playing: boolean; reduced: boolean };
function readPalette(): Palette {
  const css = getComputedStyle(document.documentElement);
  const canvas = document.createElement('canvas'); canvas.width = canvas.height = 1;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  const result = {} as Palette;
  for (const name of ['background', 'primary', 'metal', 'metal-dark', 'starlight', 'nebula', 'light-core'] as const) {
    if (!ctx) continue;
    ctx.fillStyle = css.getPropertyValue(`--${name}`).trim(); ctx.fillRect(0, 0, 1, 1);
    const p = ctx.getImageData(0, 0, 1, 1).data;
    result[name] = new THREE.Color(`rgb(${p[0] ?? 0},${p[1] ?? 0},${p[2] ?? 0})`).getStyle();
  }
  return result;
}
function dialTexture(p: Palette) {
  const canvas = document.createElement('canvas'); canvas.width = canvas.height = 1024;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.translate(512, 512);
    ctx.strokeStyle = p['metal']; ctx.fillStyle = p['primary'];
    for (const radius of [370, 378, 482, 490]) { ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(0, 0, radius, 0, Math.PI * 2); ctx.stroke(); }
    const numbers = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'];
    ctx.font = '48px Georgia'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    for (let i = 0; i < 12; i++) {
      ctx.save(); ctx.rotate(i * Math.PI / 6); ctx.fillText(numbers[i] ?? '', 0, -426); ctx.restore();
    }
    for (let i = 0; i < 120; i++) {
      ctx.save(); ctx.rotate(i * Math.PI / 60); ctx.lineWidth = i % 10 === 0 ? 3 : 1;
      ctx.beginPath(); ctx.moveTo(0, -490); ctx.lineTo(0, i % 10 === 0 ? -465 : -480); ctx.stroke(); ctx.restore();
    }
    // Etched, imperfect metal catches light without a flat surface.
    for (let i = 0; i < 2200; i++) {
      const a = i * 2.399; const r = 372 + (i * 37 % 116);
      ctx.globalAlpha = 0.15; ctx.fillRect(Math.cos(a) * r, Math.sin(a) * r, 2, 1);
    }
  }
  const texture = new THREE.CanvasTexture(canvas); texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}
function lightTexture(p: Palette) {
  const canvas = document.createElement('canvas'); canvas.width = canvas.height = 128;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
    gradient.addColorStop(0, p['light-core']); gradient.addColorStop(0.08, p['primary']);
    gradient.addColorStop(0.25, p['metal']); gradient.addColorStop(1, 'transparent');
    ctx.fillStyle = gradient; ctx.fillRect(0, 0, 128, 128);
  }
  const texture = new THREE.CanvasTexture(canvas); texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}
function Teeth({ color }: { color: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  useEffect(() => {
    if (!ref.current) return;
    const dummy = new THREE.Object3D();
    for (let i = 0; i < 96; i++) {
      const angle = i / 96 * Math.PI * 2;
      dummy.position.set(Math.sin(angle) * 4.76, Math.cos(angle) * 4.76, 0);
      dummy.rotation.z = -angle; dummy.updateMatrix(); ref.current.setMatrixAt(i, dummy.matrix);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  }, []);
  return <instancedMesh ref={ref} args={[undefined, undefined, 96]}><boxGeometry args={[0.055, 0.14, 0.09]} /><meshStandardMaterial color={color} metalness={0.8} roughness={0.4} /></instancedMesh>;
}
function Clock({ p, texture }: { p: Palette; texture: THREE.Texture }) {
  return <>
    <mesh><ringGeometry args={[3.5, 4.64, 128]} /><meshStandardMaterial color={p['metal-dark']} metalness={0.8} roughness={0.48} side={THREE.DoubleSide} /></mesh>
    <mesh position={[0, 0, 0.03]}><planeGeometry args={[9.65, 9.65]} /><meshBasicMaterial map={texture} transparent opacity={0.95} depthWrite={false} side={THREE.DoubleSide} /></mesh>
    {[3.5, 3.58, 4.59, 4.68].map((r, i) => <mesh key={r}><torusGeometry args={[r, i % 2 === 0 ? 0.045 : 0.018, 6, 128]} /><meshStandardMaterial color={p['metal']} metalness={0.88} roughness={0.28} /></mesh>)}
    <mesh rotation={[0, 0, 0.2]}><torusGeometry args={[3.28, 0.012, 4, 96]} /><meshStandardMaterial color={p['primary']} metalness={0.8} roughness={0.35} /></mesh>
    <Teeth color={p['metal']} />

  </>;
}
function Universe({ p, playback, onReady }: { p: Palette; playback: MutableRefObject<Playback>; onReady: () => void }) {
  const tunnel = useRef<THREE.Group>(null); const stars = useRef<THREE.Points>(null); const glow = useRef<THREE.Sprite>(null);
  const ready = useRef(false);
  const dolly = useMemo(() => ({ z: 8 }), []);
  const timeline = useMemo(() => gsap.timeline({ paused: true }).to(dolly, { z: -102, duration: 38, ease: "power1.in" }), [dolly]);
  useEffect(() => () => { timeline.kill(); }, [timeline]);
  const dial = useMemo(() => dialTexture(p), [p]);
  const light = useMemo(() => lightTexture(p), [p]);
  const starPositions = useMemo(() => {
    const arr = new Float32Array(2200 * 3);
    for (let i = 0; i < 2200; i++) {
      const a = i * 2.39996; const r = 5 + (i * 73 % 240) / 10;
      arr[i * 3] = Math.cos(a) * r; arr[i * 3 + 1] = Math.sin(a) * r; arr[i * 3 + 2] = -(i * 17 % 160);
    }
    return arr;
  }, []);
  useEffect(() => () => { dial.dispose(); light.dispose(); }, [dial, light]);
  useFrame(({ camera, size }, delta) => {
    const state = playback.current;
    if (state.playing && !state.reduced) state.seconds = Math.min(38, state.seconds + Math.min(delta, 0.05));
    const { progress } = journeyAt(state.seconds, state.reduced);
    timeline.seek(state.reduced ? 0 : state.seconds);
    const travel = 8 - dolly.z;
    camera.position.set(size.width < 640 ? 0 : -2.5 * (1 - progress), 0.2 * (1 - progress), 8 - travel);
    camera.lookAt(0, 0, camera.position.z - 30);
    tunnel.current?.children.forEach((ring, i) => {
      const base = -5 - i * 11;
      ring.position.z = base - Math.max(0, Math.ceil((camera.position.z - base - 3) / -110)) * 110;
      // Keep passed rings in front of the camera, recycling through a deep tunnel.
      while (ring.position.z > camera.position.z + 2) ring.position.z -= 110;
      ring.rotation.z = i * 0.22 + (state.reduced ? 0 : state.seconds * (i % 2 ? -0.025 : 0.018));
    });
    if (stars.current) stars.current.position.z = travel % 40;
    if (glow.current) { glow.current.position.z = camera.position.z - 95; const s = 18 + progress * 35; glow.current.scale.set(s, s, 1); }
    if (!ready.current) { ready.current = true; requestAnimationFrame(onReady); }
  });
  return <>
    <color attach="background" args={[p['background']]} />
    <fog attach="fog" args={[p['background'], 20, 120]} />
    <ambientLight intensity={0.6} />
    <directionalLight position={[4, 5, 8]} color={p['primary']} intensity={3} />
    <directionalLight position={[-5, -2, 2]} color={p['starlight']} intensity={1.7} />
    <Environment resolution={64}><Lightformer intensity={3} position={[0, 6, 2]} scale={[12, 8, 1]} color={p['primary']} /><Lightformer intensity={2} position={[-6, 0, -2]} rotation-y={Math.PI / 2} scale={[15, 6, 1]} color={p['starlight']} /></Environment>
    <group ref={tunnel}>{Array.from({ length: 10 }, (_, i) => <group key={i} position={[0, 0, -5 - i * 11]}><Clock p={p} texture={dial} /></group>)}</group>
    <points ref={stars}><bufferGeometry><bufferAttribute attach="attributes-position" args={[starPositions, 3]} /></bufferGeometry><pointsMaterial color={p['starlight']} size={0.033} transparent opacity={0.8} sizeAttenuation depthWrite={false} /></points>
    <sprite ref={glow} position={[0, 0, -90]} scale={[24, 24, 1]}><spriteMaterial map={light} transparent blending={THREE.AdditiveBlending} depthWrite={false} fog={false} /></sprite>
    <sprite position={[-18, 10, -65]} scale={[80, 26, 1]}><spriteMaterial map={light} color={p['nebula']} transparent opacity={0.3} blending={THREE.AdditiveBlending} depthWrite={false} fog={false} /></sprite>
  </>;
}
export default function ClockTunnel({ playback, onReady }: { playback: MutableRefObject<Playback>; onReady: () => void }) {
  const [palette, setPalette] = useState<Palette | null>(null);
  useEffect(() => setPalette(readPalette()), []);
  if (!palette) return null;
  return <Canvas dpr={[1, 1.5]} camera={{ position: [0, 0, 8], fov: 52, near: 0.1, far: 200 }} gl={{ antialias: true, alpha: false, powerPreference: 'high-performance' }}><Universe p={palette} playback={playback} onReady={onReady} /></Canvas>;
}
