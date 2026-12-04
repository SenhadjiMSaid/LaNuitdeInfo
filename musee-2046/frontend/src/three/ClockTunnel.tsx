import { useEffect, useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Environment, Lightformer } from "@react-three/drei";
import * as THREE from "three";
import { museum } from "@/data/museum";
import { JOURNEY_DURATION, journeyAt, type PlaybackState } from "./journey";

// Tunnel d'horloges astronomiques : la caméra traverse une spirale infinie de cadrans
// jusqu'à une lumière d'arrivée.

// Couleurs du musée : nuit bleutée, cyan des interfaces, jaune lunaire des accents.
const PALETTE = {
  background: "#070d1c",
  lunar: "#f0d272",
  cyan: "#62cfee",
  steel: "#5d86b4",
  hull: "#13213b",
  starlight: "#d3e6ff",
  nebula: "#1f3d70",
  lightCore: "#fff6d6",
};

// Sur le cadran, les heures sont remplacées par les années de l'archive, de deux en deux.
const YEARS = Array.from(
  { length: Math.floor((museum.end_year - museum.start_year) / 2) + 1 },
  (_, index) => String(museum.start_year + index * 2),
);

function dialTexture() {
  const p = PALETTE;
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1024;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.translate(512, 512);
    ctx.strokeStyle = p.cyan;
    ctx.globalAlpha = 0.55;
    for (const radius of [372, 488]) {
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(0, 0, radius, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.globalAlpha = 0.25;
    ctx.setLineDash([4, 10]);
    ctx.beginPath();
    ctx.arc(0, 0, 382, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;
    ctx.fillStyle = p.lunar;
    ctx.font = '500 34px "Space Grotesk", "Segoe UI", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    YEARS.forEach((year, index) => {
      ctx.save();
      ctx.rotate((index / YEARS.length) * Math.PI * 2);
      ctx.fillText(year, 0, -430);
      ctx.restore();
    });
    ctx.strokeStyle = p.cyan;
    for (let i = 0; i < 120; i++) {
      ctx.save();
      ctx.rotate((i * Math.PI) / 60);
      ctx.globalAlpha = i % 10 === 0 ? 0.9 : 0.4;
      ctx.lineWidth = i % 10 === 0 ? 3 : 1.2;
      ctx.beginPath();
      ctx.moveTo(0, -488);
      ctx.lineTo(0, i % 10 === 0 ? -462 : -478);
      ctx.stroke();
      ctx.restore();
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function lightTexture() {
  const p = PALETTE;
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 128;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
    gradient.addColorStop(0, p.lightCore);
    gradient.addColorStop(0.1, p.lunar);
    gradient.addColorStop(0.3, p.cyan);
    gradient.addColorStop(1, "transparent");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 128, 128);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function Teeth({ color }: { color: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  useEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    const dummy = new THREE.Object3D();
    for (let i = 0; i < 96; i++) {
      const angle = (i / 96) * Math.PI * 2;
      dummy.position.set(Math.sin(angle) * 4.76, Math.cos(angle) * 4.76, 0);
      dummy.rotation.z = -angle;
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
    }
    mesh.instanceMatrix.needsUpdate = true;
  }, []);
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, 96]}>
      <boxGeometry args={[0.055, 0.14, 0.09]} />
      <meshStandardMaterial
        color={color}
        emissive={color}
        emissiveIntensity={0.25}
        metalness={0.7}
        roughness={0.4}
      />
    </instancedMesh>
  );
}

function Clock({ texture }: { texture: THREE.Texture }) {
  const p = PALETTE;
  return (
    <>
      <mesh>
        <ringGeometry args={[3.5, 4.64, 128]} />
        <meshStandardMaterial
          color={p.hull}
          metalness={0.55}
          roughness={0.35}
          transparent
          opacity={0.72}
          side={THREE.DoubleSide}
        />
      </mesh>
      <mesh position={[0, 0, 0.03]}>
        <planeGeometry args={[9.65, 9.65]} />
        <meshBasicMaterial map={texture} transparent depthWrite={false} side={THREE.DoubleSide} />
      </mesh>
      {[3.5, 4.68].map((radius) => (
        <mesh key={radius}>
          <torusGeometry args={[radius, 0.03, 6, 128]} />
          <meshStandardMaterial
            color={p.steel}
            emissive={p.cyan}
            emissiveIntensity={0.55}
            metalness={0.7}
            roughness={0.3}
          />
        </mesh>
      ))}
      <mesh rotation={[0, 0, 0.2]}>
        <torusGeometry args={[3.28, 0.012, 4, 96, Math.PI * 1.4]} />
        <meshBasicMaterial color={p.lunar} transparent opacity={0.85} />
      </mesh>
      <Teeth color={p.steel} />
    </>
  );
}

interface TunnelProps {
  playback: { current: PlaybackState };
  onReady: () => void;
}

function Universe({ playback, onReady }: TunnelProps) {
  const p = PALETTE;
  const tunnel = useRef<THREE.Group>(null);
  const stars = useRef<THREE.Points>(null);
  const glow = useRef<THREE.Sprite>(null);
  const ready = useRef(false);
  const dial = useMemo(() => dialTexture(), []);
  const light = useMemo(() => lightTexture(), []);
  const starPositions = useMemo(() => {
    const arr = new Float32Array(2200 * 3);
    for (let i = 0; i < 2200; i++) {
      const a = i * 2.39996;
      const r = 5 + ((i * 73) % 240) / 10;
      arr[i * 3] = Math.cos(a) * r;
      arr[i * 3 + 1] = Math.sin(a) * r;
      arr[i * 3 + 2] = -((i * 17) % 160);
    }
    return arr;
  }, []);
  useEffect(
    () => () => {
      dial.dispose();
      light.dispose();
    },
    [dial, light],
  );

  useFrame(({ camera, size }, delta) => {
    const state = playback.current;
    if (state.playing && !state.reduced) {
      state.seconds = Math.min(JOURNEY_DURATION, state.seconds + Math.min(delta, 0.05));
    }
    const { progress } = journeyAt(state.seconds, state.reduced);
    // Accélération progressive : de z = 8 à z = −102.
    const travel = state.reduced ? 0 : 110 * progress * progress;
    // Sur grand écran, le tunnel s'ouvre à droite (le texte occupe la gauche) puis se recentre pendant le voyage.
    const opening = 1 - Math.min(1, progress * 3);
    const side = size.width < 760 ? 0 : -5.6 * opening;
    const lift = size.width < 760 ? -3.6 * opening : 0;
    camera.position.set(side, lift, 8 - travel);
    camera.lookAt(side, lift, camera.position.z - 30);
    tunnel.current?.children.forEach((ring, i) => {
      ring.position.z = -5 - i * 11;
      // Les cadrans déjà franchis repartent au fond : le tunnel paraît infini.
      while (ring.position.z > camera.position.z + 2) ring.position.z -= 110;
      ring.rotation.z = i * 0.22 + (state.reduced ? 0 : state.seconds * (i % 2 ? -0.025 : 0.018));
    });
    if (stars.current) stars.current.position.z = travel % 40;
    if (glow.current) {
      glow.current.position.z = camera.position.z - 95;
      const s = 18 + progress * 35;
      glow.current.scale.set(s, s, 1);
    }
    if (!ready.current) {
      ready.current = true;
      requestAnimationFrame(onReady);
    }
  });

  return (
    <>
      <color attach="background" args={[p.background]} />
      <fog attach="fog" args={[p.background, 20, 120]} />
      <ambientLight intensity={0.5} color="#839fd4" />
      <directionalLight position={[4, 5, 8]} color={p.cyan} intensity={2.2} />
      <directionalLight position={[-5, -2, 2]} color={p.lunar} intensity={1.1} />
      <Environment resolution={64}>
        <Lightformer intensity={3} position={[0, 6, 2]} scale={[12, 8, 1]} color={p.cyan} />
        <Lightformer
          intensity={2}
          position={[-6, 0, -2]}
          rotation={[0, Math.PI / 2, 0]}
          scale={[15, 6, 1]}
          color={p.starlight}
        />
      </Environment>
      <group ref={tunnel}>
        {Array.from({ length: 10 }, (_, i) => (
          <group key={i} position={[0, 0, -5 - i * 11]}>
            <Clock texture={dial} />
          </group>
        ))}
      </group>
      <points ref={stars}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[starPositions, 3]} />
        </bufferGeometry>
        <pointsMaterial
          color={p.starlight}
          size={0.033}
          transparent
          opacity={0.8}
          sizeAttenuation
          depthWrite={false}
        />
      </points>
      <sprite ref={glow} position={[0, 0, -90]} scale={[24, 24, 1]}>
        <spriteMaterial
          map={light}
          transparent
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          fog={false}
        />
      </sprite>
      <sprite position={[-18, 10, -65]} scale={[80, 26, 1]}>
        <spriteMaterial
          map={light}
          color={p.nebula}
          transparent
          opacity={0.3}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          fog={false}
        />
      </sprite>
    </>
  );
}

export default function ClockTunnel({ playback, onReady }: TunnelProps) {
  return (
    <Canvas
      dpr={[1, 1.5]}
      camera={{ position: [0, 0, 8], fov: 52, near: 0.1, far: 200 }}
      gl={{ antialias: true, alpha: false, powerPreference: "high-performance" }}
    >
      <Universe playback={playback} onReady={onReady} />
    </Canvas>
  );
}
