import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import { Billboard, Html, OrbitControls, Stars, useCursor } from "@react-three/drei";
import { useFrame, useThree } from "@react-three/fiber";
import { ArrowUpRight } from "lucide-react";
import * as THREE from "three";
import { RoomGlyph } from "@/components/museum/RoomIcon";
import { cssVars } from "@/components/museum/museum-context";
import type { Room } from "@/data/museum";
import { makeParticlePositions } from "./shared";

// Distance caméra ↔ centre du hall : valeur d'arrivée (cf. SceneCanvas) et limites du zoom.
const DEFAULT_DISTANCE = Math.hypot(6.4, 15.4);
const MIN_DISTANCE = 7;
const MAX_DISTANCE = 22;

export type ZoomRequest = number | "reset";
type HtmlPortal = RefObject<HTMLElement>;

interface ControlsLike {
  object: THREE.Object3D;
  target: THREE.Vector3;
  update: () => void;
}

// Chaque pavillon est un médaillon lumineux qui porte le signe de sa salle,
// entouré de deux halos en 3D.
function Pavilion({
  salle,
  index,
  count,
  onSelect,
  reducedMotion,
  htmlPortal,
}: {
  salle: Room;
  index: number;
  count: number;
  onSelect: (id: string) => void;
  reducedMotion: boolean;
  htmlPortal: HtmlPortal;
}) {
  const group = useRef<THREE.Group>(null);
  const halo = useRef<THREE.Mesh>(null);
  const arc = useRef<THREE.Mesh>(null);
  const [hovered, setHovered] = useState(false);
  useCursor(hovered);
  const angle = (index / count) * Math.PI * 2 + Math.PI / 8;

  useFrame((state, delta) => {
    if (!group.current) return;
    const time = state.clock.elapsedTime;
    group.current.position.y = reducedMotion ? 0 : Math.sin(time * 0.9 + index) * 0.12;
    const target = hovered ? 1.15 : 1;
    const scale = group.current.scale.x + (target - group.current.scale.x) * Math.min(1, delta * 9);
    group.current.scale.setScalar(scale);
    if (!reducedMotion) {
      if (halo.current) halo.current.rotation.z = time * 0.35 + index;
      if (arc.current) arc.current.rotation.z = -time * 0.55 - index;
    }
  });

  const activate = () => setHovered(true);
  const deactivate = () => setHovered(false);

  return (
    <group position={[Math.sin(angle) * 6.7, 0, Math.cos(angle) * 6.7]}>
      <group ref={group}>
        <Billboard>
          <mesh
            onClick={(event) => {
              event.stopPropagation();
              onSelect(salle.id);
            }}
            onPointerOver={(event) => {
              event.stopPropagation();
              activate();
            }}
            onPointerOut={deactivate}
          >
            <circleGeometry args={[0.74, 48]} />
            <meshBasicMaterial
              color={salle.couleur}
              transparent
              opacity={hovered ? 0.2 : 0.08}
              depthWrite={false}
            />
          </mesh>
          <mesh ref={halo}>
            <ringGeometry args={[0.8, 0.83, 72, 1, 0, Math.PI * 1.55]} />
            <meshBasicMaterial
              color={salle.couleur}
              transparent
              opacity={hovered ? 0.95 : 0.55}
              side={THREE.DoubleSide}
              depthWrite={false}
            />
          </mesh>
          <mesh ref={arc}>
            <ringGeometry args={[0.92, 0.94, 72, 1, 0, Math.PI * 0.7]} />
            <meshBasicMaterial
              color={salle.couleur}
              transparent
              opacity={hovered ? 0.7 : 0.3}
              side={THREE.DoubleSide}
              depthWrite={false}
            />
          </mesh>
        </Billboard>
        <pointLight color={salle.couleur} intensity={hovered ? 10 : 4} distance={5} decay={2} />
        <Html portal={htmlPortal} center distanceFactor={10} zIndexRange={[15, 0]}>
          <button
            type="button"
            className={`pavilion-marker ${hovered ? "is-hovered" : ""}`}
            style={cssVars({ "--room-color": salle.couleur })}
            onClick={() => onSelect(salle.id)}
            onMouseEnter={activate}
            onMouseLeave={deactivate}
            onFocus={activate}
            onBlur={deactivate}
            aria-label={`Entrer dans la salle ${salle.name}`}
          >
            <span className="pavilion-sign" aria-hidden="true">
              <RoomGlyph roomId={salle.id} size={26} />
            </span>
            <span className="pavilion-name">
              <span>{String(index + 1).padStart(2, "0")}</span>
              {salle.name}
              <ArrowUpRight size={14} aria-hidden="true" />
            </span>
          </button>
        </Html>
      </group>
    </group>
  );
}

function MemoryCore({
  reducedMotion,
  htmlPortal,
}: {
  reducedMotion: boolean;
  htmlPortal: HtmlPortal;
}) {
  const core = useRef<THREE.Group>(null);
  const particles = useRef<THREE.Points>(null);
  const positions = useMemo(() => makeParticlePositions(260, 2.2, 4602), []);

  useFrame((state) => {
    const time = state.clock.elapsedTime;
    if (core.current) {
      core.current.rotation.y = reducedMotion ? 0.2 : time * 0.12;
      core.current.rotation.x = reducedMotion ? 0.15 : 0.15 + Math.sin(time * 0.35) * 0.08;
    }
    if (particles.current) particles.current.rotation.y = reducedMotion ? 0 : -time * 0.045;
  });

  return (
    <group>
      <group ref={core}>
        <mesh>
          <icosahedronGeometry args={[0.85, 2]} />
          <meshStandardMaterial
            color="#fff0b0"
            emissive="#f4d77a"
            emissiveIntensity={2.4}
            roughness={0.25}
          />
        </mesh>
        <mesh scale={1.45}>
          <icosahedronGeometry args={[0.85, 1]} />
          <meshBasicMaterial color="#b6edf4" wireframe transparent opacity={0.24} />
        </mesh>
        {[1.5, 1.85, 2.15].map((radius, index) => (
          <mesh key={radius} rotation={[Math.PI / 2.4 + index * 0.25, index * 0.5, 0]}>
            <torusGeometry args={[radius, 0.012, 6, 100]} />
            <meshBasicMaterial
              color={index === 1 ? "#f4d77a" : "#7cc8ff"}
              transparent
              opacity={0.36 - index * 0.06}
            />
          </mesh>
        ))}
      </group>
      <points ref={particles}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[positions, 3]} />
        </bufferGeometry>
        <pointsMaterial
          color="#f7dfa0"
          size={0.026}
          transparent
          opacity={0.7}
          sizeAttenuation
          depthWrite={false}
        />
      </points>
      <pointLight color="#f4d77a" intensity={32} distance={12} decay={2} />
      <Html
        portal={htmlPortal}
        center
        position={[0, 2.3, 0]}
        distanceFactor={12}
        zIndexRange={[12, 0]}
      >
        <div className="core-label" aria-hidden="true">
          <span /> CŒUR DE MÉMOIRE <span />
        </div>
      </Html>
    </group>
  );
}

export default function HallScene({
  salles,
  onSelect,
  reducedMotion,
  controlsEnabled,
  htmlPortal,
}: {
  salles: Room[];
  onSelect: (id: string) => void;
  reducedMotion: boolean;
  controlsEnabled: boolean;
  htmlPortal: HtmlPortal;
}) {
  const group = useRef<THREE.Group>(null);
  const { viewport } = useThree();
  const controls = useThree((state) => state.controls) as unknown as ControlsLike | null;
  const zoomTarget = useRef<number | null>(null);
  const zoomedRef = useRef(false);
  // Sur grand écran, le texte occupe la gauche : l'anneau se place dans l'espace libre à droite.
  const wide = viewport.aspect > 1.3;
  const scale = wide ? Math.min(0.9, viewport.width / 20) : Math.min(0.9, viewport.width / 13.5);
  const offsetX = wide ? viewport.width * 0.155 : 0;

  // Zoom : molette / pincement (OrbitControls) ou boutons de l'interface,
  // qui envoient un événement « musee-zoom » (facteur de distance, ou « reset »).
  useEffect(() => {
    const onZoom = (event: Event) => {
      if (!controls) return;
      const detail = (event as CustomEvent<ZoomRequest>).detail;
      const distance = controls.object.position.distanceTo(controls.target);
      zoomTarget.current =
        detail === "reset"
          ? DEFAULT_DISTANCE
          : Math.min(MAX_DISTANCE, Math.max(MIN_DISTANCE, distance * detail));
    };
    window.addEventListener("musee-zoom", onZoom);
    return () => window.removeEventListener("musee-zoom", onZoom);
  }, [controls]);

  // En quittant le hall, l'interface ne doit pas rester en état « zoomé ».
  useEffect(
    () => () => {
      window.dispatchEvent(new CustomEvent("musee-zoomed", { detail: false }));
    },
    [],
  );

  useFrame((state, delta) => {
    if (controls && zoomTarget.current !== null) {
      const offset = controls.object.position.clone().sub(controls.target);
      const distance = offset.length();
      const next = reducedMotion
        ? zoomTarget.current
        : distance + (zoomTarget.current - distance) * Math.min(1, delta * 7);
      offset.setLength(next);
      controls.object.position.copy(controls.target).add(offset);
      controls.update();
      if (Math.abs(next - zoomTarget.current) < 0.02) zoomTarget.current = null;
    }
    // Plus on zoome, plus la vue se recentre sur l'anneau (décalé à droite en vue d'ensemble).
    if (controls && controlsEnabled) {
      const distance = controls.object.position.distanceTo(controls.target);
      const closeness = Math.min(
        1,
        Math.max(0, (DEFAULT_DISTANCE - distance) / (DEFAULT_DISTANCE - MIN_DISTANCE)),
      );
      const zoomed = closeness > 0.12;
      if (zoomed !== zoomedRef.current) {
        zoomedRef.current = zoomed;
        window.dispatchEvent(new CustomEvent("musee-zoomed", { detail: zoomed }));
      }
      const shift = offsetX * closeness - controls.target.x;
      if (Math.abs(shift) > 0.001) {
        controls.target.x += shift;
        controls.object.position.x += shift;
        controls.update();
      }
    }
    if (!group.current || reducedMotion) return;
    const blend = Math.min(1, delta * 2.4);
    group.current.rotation.y += (state.pointer.x * 0.045 - group.current.rotation.y) * blend;
    group.current.rotation.x += (-state.pointer.y * 0.018 - group.current.rotation.x) * blend;
  });

  return (
    <>
      <color attach="background" args={["#060b18"]} />
      <fog attach="fog" args={["#060b18", 19, 42]} />
      <ambientLight intensity={0.38} color="#7796cf" />
      <directionalLight position={[-5, 8, 7]} intensity={1.6} color="#dcecff" />
      <Stars
        radius={65}
        depth={32}
        count={800}
        factor={2.6}
        saturation={0.12}
        fade
        speed={reducedMotion ? 0 : 0.18}
      />
      <group ref={group} scale={scale} position={[offsetX, wide ? 0.1 : -1.6, 0]}>
        <MemoryCore reducedMotion={reducedMotion} htmlPortal={htmlPortal} />
        {salles.map((salle, index) => (
          <Pavilion
            key={salle.id}
            salle={salle}
            index={index}
            count={salles.length}
            onSelect={onSelect}
            reducedMotion={reducedMotion}
            htmlPortal={htmlPortal}
          />
        ))}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.65, 0]}>
          <ringGeometry args={[2.8, 8.4, 96]} />
          <meshBasicMaterial
            color="#132541"
            transparent
            opacity={0.32}
            side={THREE.DoubleSide}
            depthWrite={false}
          />
        </mesh>
        {[3.1, 5.6, 8.2].map((radius) => (
          <mesh key={radius} rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.62, 0]}>
            <ringGeometry args={[radius, radius + 0.014, 96]} />
            <meshBasicMaterial color="#5b9ab6" transparent opacity={0.2} side={THREE.DoubleSide} />
          </mesh>
        ))}
      </group>
      <OrbitControls
        makeDefault
        enabled={controlsEnabled}
        enablePan={false}
        enableDamping={!reducedMotion}
        dampingFactor={0.06}
        rotateSpeed={0.32}
        enableZoom
        zoomSpeed={0.6}
        minDistance={MIN_DISTANCE}
        maxDistance={MAX_DISTANCE}
        minPolarAngle={Math.PI / 3.2}
        maxPolarAngle={Math.PI / 1.95}
        minAzimuthAngle={-0.55}
        maxAzimuthAngle={0.55}
        target={[0, 0, 0]}
      />
    </>
  );
}
