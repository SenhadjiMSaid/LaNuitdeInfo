import { useEffect, useRef, type RefObject } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useNavigate, useRouterState } from "@tanstack/react-router";
import * as THREE from "three";
import {
  achievementsOfRoom,
  filterByStatus,
  getAchievement,
  getRoom,
  parseStatus,
  rooms,
  toStatusSearch,
} from "@/data/museum";
import { useMuseumData } from "@/hooks/use-live-museum";
import { isReadingPage } from "@/lib/page-routes";
import HallScene from "./HallScene";
import RoomScene from "./RoomScene";

// La caméra glisse vers la vue du hall ou celle d'une salle à chaque changement de page.
function CameraRig({ inHall, reducedMotion }: { inHall: boolean; reducedMotion: boolean }) {
  const { camera } = useThree();
  const transition = useRef<{ elapsed: number; from: THREE.Vector3; to: THREE.Vector3 } | null>(
    null,
  );

  useEffect(() => {
    transition.current = {
      elapsed: reducedMotion ? 1.1 : 0,
      from: camera.position.clone(),
      to: inHall ? new THREE.Vector3(0, 6.4, 15.4) : new THREE.Vector3(0, 0.8, 20.5),
    };
  }, [camera, inHall, reducedMotion]);

  useFrame((_, delta) => {
    const current = transition.current;
    if (!current) return;
    current.elapsed += delta;
    const raw = Math.min(1, current.elapsed / 1.1);
    const progress = 1 - Math.pow(1 - raw, 3);
    camera.position.lerpVectors(current.from, current.to, progress);
    camera.lookAt(0, 0, 0);
    if (raw === 1) transition.current = null;
  });
  return null;
}

export default function SceneCanvas({
  reducedMotion,
  htmlPortal,
}: {
  reducedMotion: boolean;
  htmlPortal: RefObject<HTMLDivElement | null>;
}) {
  const navigate = useNavigate();
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  useMuseumData();
  const statusFilter =
    useRouterState({
      select: (state) => parseStatus((state.location.search as Record<string, unknown>)["statut"]),
    }) ?? "all";
  const portal = htmlPortal as RefObject<HTMLElement>;

  const roomMatch = /^\/salle\/([^/]+)/.exec(pathname);
  const expoMatch = /^\/expo\/([^/]+)/.exec(pathname);
  const achievement = expoMatch?.[1] ? getAchievement(decodeURIComponent(expoMatch[1])) : undefined;
  const roomId = roomMatch?.[1] ? decodeURIComponent(roomMatch[1]) : achievement?.room_id;
  const room = roomId ? getRoom(roomId) : undefined;
  const roomAchievements = room ? filterByStatus(achievementsOfRoom(room.id), statusFilter) : [];
  const expoActive = isReadingPage(pathname);

  return (
    <div className={`scene-layer ${expoActive ? "scene-is-hidden" : ""}`} aria-hidden="true">
      <div className="scene-fallback" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
      <Canvas
        dpr={[1, 1.5]}
        camera={{ position: [0, 0.6, 11], fov: 48, near: 0.1, far: 120 }}
        gl={{ antialias: true, alpha: false, powerPreference: "low-power" }}
        frameloop={expoActive ? "never" : "always"}
        performance={{ min: 0.5 }}
        eventPrefix="client"
      >
        <CameraRig inHall={!room} reducedMotion={reducedMotion} />
        {room ? (
          <RoomScene
            salle={room}
            expositions={roomAchievements}
            onOpen={(id) => void navigate({ to: "/expo/$id", params: { id } })}
            reducedMotion={reducedMotion}
            htmlPortal={portal}
          />
        ) : (
          <HallScene
            salles={rooms}
            onSelect={(id) =>
              void navigate({
                to: "/salle/$id",
                params: { id },
                search: toStatusSearch(statusFilter),
              })
            }
            reducedMotion={reducedMotion}
            controlsEnabled={pathname === "/"}
            htmlPortal={portal}
          />
        )}
      </Canvas>
    </div>
  );
}
