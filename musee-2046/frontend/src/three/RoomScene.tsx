import { useMemo, useRef, useState, type RefObject } from "react";
import { Float, Html, Stars, useCursor } from "@react-three/drei";
import { useFrame, useThree } from "@react-three/fiber";
import { ArrowUpRight } from "lucide-react";
import * as THREE from "three";
import { AchievementImage } from "@/components/museum/AchievementImage";
import { StatusBadge } from "@/components/museum/StatusBadge";
import { cssVars } from "@/components/museum/museum-context";
import { REALITY_STATUSES, type Achievement, type Room } from "@/data/museum";
import { makeParticlePositions } from "./shared";

type HtmlPortal = RefObject<HTMLElement>;

function MemoryParticles({
  seed,
  color,
  reducedMotion,
}: {
  seed: number;
  color: string;
  reducedMotion: boolean;
}) {
  const points = useRef<THREE.Points>(null);
  const positions = useMemo(() => makeParticlePositions(34, 2.8, seed), [seed]);
  useFrame((state) => {
    if (!points.current) return;
    const time = state.clock.elapsedTime;
    points.current.rotation.y = reducedMotion ? 0.25 : time * 0.06 + seed;
    points.current.position.y = reducedMotion ? 0 : Math.sin(time * 0.45 + seed) * 0.12;
  });
  return (
    <points ref={points}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
      </bufferGeometry>
      <pointsMaterial
        color={color}
        size={0.045}
        transparent
        opacity={0.58}
        sizeAttenuation
        depthWrite={false}
      />
    </points>
  );
}

function MemoryCard({
  expo,
  position,
  index,
  color,
  onOpen,
  reducedMotion,
  htmlPortal,
}: {
  expo: Achievement;
  position: [number, number, number];
  index: number;
  color: string;
  onOpen: (id: string) => void;
  reducedMotion: boolean;
  htmlPortal: HtmlPortal;
}) {
  const [hovered, setHovered] = useState(false);
  const mesh = useRef<THREE.Mesh>(null);
  useCursor(hovered);
  const seed = 2046 + index * 31 + expo.year;

  useFrame((state) => {
    if (!mesh.current) return;
    mesh.current.rotation.z = reducedMotion
      ? 0
      : Math.sin(state.clock.elapsedTime * 0.32 + index) * 0.008;
  });

  return (
    <Float
      speed={reducedMotion ? 0 : 1.15}
      rotationIntensity={reducedMotion ? 0 : 0.035}
      floatIntensity={reducedMotion ? 0 : 0.12}
      floatingRange={[-0.06, 0.06]}
    >
      <group position={position}>
        <mesh
          ref={mesh}
          onClick={(event) => {
            event.stopPropagation();
            onOpen(expo.id);
          }}
          onPointerOver={(event) => {
            event.stopPropagation();
            setHovered(true);
          }}
          onPointerOut={() => setHovered(false)}
        >
          <boxGeometry args={[3.25, 4.15, 0.075]} />
          <meshPhysicalMaterial
            color={hovered ? color : "#17243c"}
            emissive={color}
            emissiveIntensity={hovered ? 0.3 : 0.05}
            transparent
            opacity={hovered ? 0.34 : 0.18}
            roughness={0.18}
            metalness={0.25}
            depthWrite={false}
          />
        </mesh>
        <MemoryParticles seed={seed} color={color} reducedMotion={reducedMotion} />
        <Html
          portal={htmlPortal}
          transform
          center
          position={[0, 0, 0.07]}
          distanceFactor={6.4}
          zIndexRange={[18, 0]}
        >
          <button
            type="button"
            className="memory-card memory-card-3d"
            style={cssVars({ "--room-color": color })}
            onClick={() => onOpen(expo.id)}
            onMouseEnter={() => setHovered(true)}
            onMouseLeave={() => setHovered(false)}
            onFocus={() => setHovered(true)}
            onBlur={() => setHovered(false)}
            aria-label={`Ouvrir ${expo.title}, ${expo.year}, ${REALITY_STATUSES[expo.reality_status].label}`}
          >
            <span className="memory-image-wrap">
              <AchievementImage achievement={expo} decorative loading="eager" />
              <StatusBadge status={expo.reality_status} />
            </span>
            <span className="memory-content">
              <span className="memory-year">{expo.year}</span>
              <strong>{expo.title}</strong>
              <span className="memory-open">
                Raviver le souvenir <ArrowUpRight size={16} aria-hidden="true" />
              </span>
            </span>
          </button>
        </Html>
      </group>
    </Float>
  );
}

export default function RoomScene({
  salle,
  expositions,
  onOpen,
  reducedMotion,
  htmlPortal,
}: {
  salle: Room;
  expositions: Achievement[];
  onOpen: (id: string) => void;
  reducedMotion: boolean;
  htmlPortal: HtmlPortal;
}) {
  const { viewport } = useThree();
  const columns = Math.max(1, Math.ceil(expositions.length / 2));
  const rows = expositions.length > 1 ? 2 : 1;
  const scale = Math.min(0.92, viewport.width / (columns * 4.5 + 1), viewport.height / 13);

  return (
    <>
      <color attach="background" args={["#060b18"]} />
      <fog attach="fog" args={["#060b18", 16, 40]} />
      <ambientLight intensity={0.45} color="#839fd4" />
      <directionalLight position={[-5, 7, 8]} intensity={1.7} color={salle.couleur} />
      <Stars
        radius={65}
        depth={30}
        count={700}
        factor={2.4}
        saturation={0.08}
        fade
        speed={reducedMotion ? 0 : 0.12}
      />
      <group scale={scale} position={[0, -1.6, 0]}>
        {expositions.map((expo, index) => {
          const row = rows === 1 || index < columns ? 0 : 1;
          const column = index - row * columns;
          const rowCount =
            row === 0 ? Math.min(columns, expositions.length) : expositions.length - columns;
          return (
            <MemoryCard
              key={expo.id}
              expo={expo}
              position={[
                (column - (rowCount - 1) / 2) * 4.4,
                rows === 1 ? 0 : row === 0 ? 2.85 : -2.85,
                0,
              ]}
              index={index}
              color={salle.couleur}
              onOpen={onOpen}
              reducedMotion={reducedMotion}
              htmlPortal={htmlPortal}
            />
          );
        })}
      </group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -5.7, -1]}>
        <circleGeometry args={[11, 64]} />
        <meshStandardMaterial
          color="#081326"
          roughness={0.4}
          metalness={0.45}
          transparent
          opacity={0.62}
        />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -5.67, -1]}>
        <ringGeometry args={[4.5, 4.53, 96]} />
        <meshBasicMaterial
          color={salle.couleur}
          transparent
          opacity={0.32}
          side={THREE.DoubleSide}
        />
      </mesh>
    </>
  );
}
