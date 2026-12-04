import { useMemo, useRef, useState } from 'react'
import { Html, OrbitControls, Stars, useCursor } from '@react-three/drei'
import { useFrame, useThree } from '@react-three/fiber'
import { ArrowUpRight } from 'lucide-react'
import RoomIcon from '../components/RoomIcon.jsx'
import { makeParticlePositions, sceneTime } from './shared.js'

function Geometry({ type }) {
  if (type === 'icosaedre') return <icosahedronGeometry args={[0.82, 0]} />
  if (type === 'octaedre') return <octahedronGeometry args={[0.9, 0]} />
  if (type === 'tore') return <torusGeometry args={[0.68, 0.22, 12, 40]} />
  if (type === 'dodecaedre') return <dodecahedronGeometry args={[0.82, 0]} />
  if (type === 'sphere') return <sphereGeometry args={[0.82, 20, 14]} />
  if (type === 'prisme') return <cylinderGeometry args={[0.75, 0.75, 1.25, 6]} />
  if (type === 'tore-noue') return <torusKnotGeometry args={[0.57, 0.18, 72, 10]} />
  return <tetrahedronGeometry args={[0.96, 0]} />
}

function Pavilion({ salle, index, count, onSelect, reducedMotion, htmlPortal }) {
  const group = useRef(null)
  const [hovered, setHovered] = useState(false)
  useCursor(hovered)
  const angle = (index / count) * Math.PI * 2 + Math.PI / 8
  const position = [Math.sin(angle) * 5.9, Math.sin(angle * 2) * 0.24, Math.cos(angle) * 5.9]

  useFrame((state, delta) => {
    if (!group.current) return
    const time = sceneTime(state.clock)
    group.current.rotation.y = reducedMotion ? angle : angle + time * (0.12 + index * 0.008)
    const target = hovered ? 1.16 : 1
    const scale = group.current.scale.x + (target - group.current.scale.x) * Math.min(1, delta * 9)
    group.current.scale.setScalar(scale)
  })

  const activate = () => setHovered(true)
  const deactivate = () => setHovered(false)

  return (
    <group position={position}>
      <group ref={group}>
        <mesh
          onClick={(event) => { event.stopPropagation(); onSelect(salle.id) }}
          onPointerOver={(event) => { event.stopPropagation(); activate() }}
          onPointerOut={deactivate}
        >
          <Geometry type={salle.forme} />
          <meshStandardMaterial
            color={salle.couleur}
            emissive={salle.couleur}
            emissiveIntensity={hovered ? 1.8 : 0.55}
            roughness={0.25}
            metalness={0.42}
            transparent
            opacity={0.86}
          />
        </mesh>
        <mesh scale={1.28} rotation={[0.25, 0.2, 0]}>
          <Geometry type={salle.forme} />
          <meshBasicMaterial color={salle.couleur} wireframe transparent opacity={hovered ? 0.58 : 0.2} />
        </mesh>
        <pointLight color={salle.couleur} intensity={hovered ? 12 : 5} distance={5} decay={2} />
      </group>
      <Html portal={htmlPortal} center position={[0, -1.35, 0]} distanceFactor={10} zIndexRange={[15, 0]}>
        <button
          type="button"
          className="pavilion-label"
          style={{ '--room-color': salle.couleur }}
          onClick={() => onSelect(salle.id)}
          onMouseEnter={activate}
          onMouseLeave={deactivate}
          onFocus={activate}
          onBlur={deactivate}
          aria-label={`Entrer dans la salle ${salle.name}`}
        >
          <RoomIcon roomId={salle.id} size={16} compact />
          <span>{String(index + 1).padStart(2, '0')}</span>{salle.name}<ArrowUpRight size={15} aria-hidden="true" />
        </button>
      </Html>
    </group>
  )
}

function MemoryCore({ reducedMotion, htmlPortal }) {
  const core = useRef(null)
  const particles = useRef(null)
  const positions = useMemo(() => makeParticlePositions(260, 2.2, 4602), [])

  useFrame((state) => {
    const time = sceneTime(state.clock)
    if (core.current) {
      core.current.rotation.y = reducedMotion ? 0.2 : time * 0.12
      core.current.rotation.x = reducedMotion ? 0.15 : 0.15 + Math.sin(time * 0.35) * 0.08
    }
    if (particles.current) particles.current.rotation.y = reducedMotion ? 0 : -time * 0.045
  })

  return (
    <group>
      <group ref={core}>
        <mesh>
          <icosahedronGeometry args={[0.85, 2]} />
          <meshStandardMaterial color="#fff0b0" emissive="#f4d77a" emissiveIntensity={2.4} roughness={0.25} />
        </mesh>
        <mesh scale={1.45}>
          <icosahedronGeometry args={[0.85, 1]} />
          <meshBasicMaterial color="#b6edf4" wireframe transparent opacity={0.24} />
        </mesh>
        {[1.5, 1.85, 2.15].map((radius, index) => (
          <mesh key={radius} rotation={[Math.PI / 2.4 + index * 0.25, index * 0.5, 0]}>
            <torusGeometry args={[radius, 0.012, 6, 100]} />
            <meshBasicMaterial color={index === 1 ? '#f4d77a' : '#7cc8ff'} transparent opacity={0.36 - index * 0.06} />
          </mesh>
        ))}
      </group>
      <points ref={particles}>
        <bufferGeometry><bufferAttribute attach="attributes-position" args={[positions, 3]} /></bufferGeometry>
        <pointsMaterial color="#f7dfa0" size={0.026} transparent opacity={0.7} sizeAttenuation depthWrite={false} />
      </points>
      <pointLight color="#f4d77a" intensity={32} distance={12} decay={2} />
      <Html portal={htmlPortal} center position={[0, 1.65, 0]} distanceFactor={12} zIndexRange={[12, 0]}>
        <div className="core-label" aria-hidden="true"><span /> CŒUR DE MÉMOIRE <span /></div>
      </Html>
    </group>
  )
}

export default function HallScene({ salles, onSelect, reducedMotion, controlsEnabled, htmlPortal }) {
  const group = useRef(null)
  const { viewport } = useThree()
  // Sur grand écran, le texte occupe la gauche et la liste des pavillons la droite :
  // on réduit un peu l'anneau et on le décale vers la droite pour qu'il reste entre les deux.
  const wide = viewport.aspect > 1.3
  const scale = wide ? Math.min(0.76, viewport.width / 23) : Math.min(0.9, viewport.width / 18)
  const offsetX = wide ? viewport.width * 0.06 : 0

  useFrame((state, delta) => {
    if (!group.current || reducedMotion) return
    const blend = Math.min(1, delta * 2.4)
    group.current.rotation.y += (state.pointer.x * 0.045 - group.current.rotation.y) * blend
    group.current.rotation.x += (-state.pointer.y * 0.018 - group.current.rotation.x) * blend
  })

  return (
    <>
      <color attach="background" args={['#060b18']} />
      <fog attach="fog" args={['#060b18', 19, 42]} />
      <ambientLight intensity={0.38} color="#7796cf" />
      <directionalLight position={[-5, 8, 7]} intensity={1.6} color="#dcecff" />
      <Stars radius={65} depth={32} count={800} factor={2.6} saturation={0.12} fade speed={reducedMotion ? 0 : 0.18} />
      <group ref={group} scale={scale} position={[offsetX, 0.75, 0]}>
        <MemoryCore reducedMotion={reducedMotion} htmlPortal={htmlPortal} />
        {salles.map((salle, index) => (
          <Pavilion key={salle.id} salle={salle} index={index} count={salles.length} onSelect={onSelect} reducedMotion={reducedMotion} htmlPortal={htmlPortal} />
        ))}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.65, 0]}>
          <ringGeometry args={[2.8, 7.8, 96]} />
          <meshBasicMaterial color="#132541" transparent opacity={0.32} side={2} depthWrite={false} />
        </mesh>
        {[3.1, 5.25, 7.5].map((radius) => (
          <mesh key={radius} rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.62, 0]}>
            <ringGeometry args={[radius, radius + 0.014, 96]} />
            <meshBasicMaterial color="#5b9ab6" transparent opacity={0.2} side={2} />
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
        minDistance={12}
        maxDistance={18}
        minPolarAngle={Math.PI / 3.2}
        maxPolarAngle={Math.PI / 1.95}
        minAzimuthAngle={-0.55}
        maxAzimuthAngle={0.55}
        target={[0, 0, 0]}
      />
    </>
  )
}
