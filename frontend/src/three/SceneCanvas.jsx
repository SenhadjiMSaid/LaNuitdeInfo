import { useEffect, useRef } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { useLocation, useNavigate } from 'react-router'
import IntroScene from './IntroScene.jsx'
import HallScene from './HallScene.jsx'
import RoomScene from './RoomScene.jsx'

function CameraRig({ pathname, introStatus, onDiveComplete, reducedMotion }) {
  const { camera } = useThree()
  const dive = useRef(null)
  const transition = useRef(null)
  const completed = useRef(false)

  useEffect(() => {
    completed.current = false
    if (introStatus === 'waiting') {
      dive.current = null
      transition.current = null
      camera.position.set(0, 0.6, 11)
      camera.fov = 48
      camera.updateProjectionMatrix()
      camera.lookAt(0, 0, 0)
      return
    }
    if (introStatus === 'diving' && !reducedMotion) {
      transition.current = null
      dive.current = {
        elapsed: 0,
        from: camera.position.clone(),
        to: new THREE.Vector3(3.4, 0.2, 2.15),
      }
      return
    }
    dive.current = null
    transition.current = {
      elapsed: reducedMotion ? 1.1 : 0,
      from: camera.position.clone(),
      to: new THREE.Vector3(...(pathname === '/' ? [0, 4.2, 16.2] : [0, 0.8, 20.5])),
    }
  }, [camera, introStatus, pathname, reducedMotion])

  useFrame((_, delta) => {
    if (dive.current) {
      const current = dive.current
      current.elapsed += delta
      const raw = Math.min(1, current.elapsed / 1.5)
      const progress = raw * raw * (3 - 2 * raw)
      camera.position.lerpVectors(current.from, current.to, progress)
      camera.fov = 48 + progress * 8
      camera.updateProjectionMatrix()
      camera.lookAt(2.6, 0, -1)
      if (raw === 1 && !completed.current) {
        completed.current = true
        onDiveComplete()
      }
      return
    }
    if (transition.current) {
      const current = transition.current
      current.elapsed += delta
      const raw = Math.min(1, current.elapsed / 1.1)
      const progress = 1 - Math.pow(1 - raw, 3)
      camera.position.lerpVectors(current.from, current.to, progress)
      camera.fov += (48 - camera.fov) * Math.min(1, delta * 6)
      camera.updateProjectionMatrix()
      camera.lookAt(0, 0, 0)
      if (raw === 1) transition.current = null
    }
  })
  return null
}

export default function SceneCanvas({ data, introStatus, onDiveComplete, reducedMotion, htmlPortal, statusFilter }) {
  const location = useLocation()
  const navigate = useNavigate()
  const pathname = location.pathname
  const roomMatch = pathname.match(/^\/salle\/([^/]+)/)
  const expoMatch = pathname.match(/^\/expo\/([^/]+)/)
  const achievement = expoMatch ? data.achievements.find((item) => item.id === expoMatch[1]) : null
  const roomId = roomMatch?.[1] || achievement?.room_id
  const room = data.rooms.find((item) => item.id === roomId)
  const roomAchievements = room
    ? data.achievements.filter((item) => item.room_id === room.id && (statusFilter === 'all' || item.reality_status === statusFilter))
    : []
  const introVisible = introStatus !== 'done'

  function openRoom(id) {
    navigate(`/salle/${id}`)
  }

  function openExpo(id) {
    navigate(`/expo/${id}`)
  }

  return (
    <div className={`scene-layer ${expoMatch ? 'scene-is-hidden' : ''}`} aria-label="Scène immersive du musée" aria-hidden={expoMatch ? 'true' : undefined}>
      <div className="scene-fallback" aria-hidden="true"><span /><span /><span /></div>
      <Canvas
        dpr={[1, 1.5]}
        camera={{ position: [0, 0.6, 11], fov: 48, near: 0.1, far: 120 }}
        gl={{ antialias: true, alpha: false, powerPreference: 'low-power' }}
        frameloop={expoMatch ? 'never' : 'always'}
        performance={{ min: 0.5 }}
        eventPrefix="client"
      >
        <CameraRig
          pathname={pathname}
          introStatus={introStatus}
          onDiveComplete={onDiveComplete}
          reducedMotion={reducedMotion}
        />
        {introVisible ? (
          <IntroScene reducedMotion={reducedMotion} />
        ) : room ? (
          <RoomScene
            salle={room}
            expositions={roomAchievements}
            onOpen={openExpo}
            reducedMotion={reducedMotion}
            htmlPortal={htmlPortal}
          />
        ) : (
          <HallScene
            salles={data.rooms}
            onSelect={openRoom}
            reducedMotion={reducedMotion}
            controlsEnabled={pathname === '/' && introStatus === 'done'}
            htmlPortal={htmlPortal}
          />
        )}
      </Canvas>
    </div>
  )
}
