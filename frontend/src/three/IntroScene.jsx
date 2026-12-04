import { useMemo, useRef } from 'react'
import { Stars } from '@react-three/drei'
import { useFrame, useThree } from '@react-three/fiber'
import { makeMoonTexture, sceneTime } from './shared.js'

function Moon({ reducedMotion }) {
  const moon = useRef(null)
  const orbit = useRef(null)
  const texture = useMemo(makeMoonTexture, [])
  const { viewport } = useThree()
  const compact = viewport.width < 8
  const position = compact ? [1.2, 2.2, -1] : [3.95, 0.15, -1]

  useFrame((state) => {
    const time = sceneTime(state.clock)
    if (moon.current) moon.current.rotation.y = reducedMotion ? 0.35 : time * 0.045
    if (orbit.current) orbit.current.rotation.z = reducedMotion ? -0.25 : -0.25 + time * 0.025
  })

  return (
    <group position={position} scale={compact ? 0.76 : 1.08}>
      <mesh ref={moon} rotation={[0.12, 0.35, -0.08]}>
        <sphereGeometry args={[2.25, 64, 64]} />
        <meshStandardMaterial map={texture} color="#f3dfaa" roughness={0.92} metalness={0.02} />
      </mesh>
      <mesh scale={1.035}>
        <sphereGeometry args={[2.25, 40, 40]} />
        <meshBasicMaterial color="#f7dc83" transparent opacity={0.055} side={1} />
      </mesh>
      <group ref={orbit} rotation={[1.15, 0.15, -0.25]}>
        <mesh>
          <torusGeometry args={[3.25, 0.012, 6, 160]} />
          <meshBasicMaterial color="#f4d77a" transparent opacity={0.55} />
        </mesh>
        <mesh rotation={[0.24, 0.2, 0.1]}>
          <torusGeometry args={[3.72, 0.008, 6, 160]} />
          <meshBasicMaterial color="#82d9ef" transparent opacity={0.28} />
        </mesh>
        {Array.from({ length: 8 }, (_, index) => {
          const angle = index / 8 * Math.PI * 2
          return (
            <mesh key={index} position={[Math.cos(angle) * 3.25, Math.sin(angle) * 3.25, 0]} rotation={[0, 0, angle]}>
              <boxGeometry args={[0.28, 0.1, 0.025]} />
              <meshBasicMaterial color={index % 2 ? '#f4d77a' : '#a9e8f2'} transparent opacity={0.75} />
            </mesh>
          )
        })}
      </group>
      <pointLight color="#f7d97c" intensity={22} distance={18} decay={2} position={[-3, 3, 5]} />
    </group>
  )
}

export default function IntroScene({ reducedMotion }) {
  return (
    <>
      <color attach="background" args={['#050914']} />
      <fog attach="fog" args={['#050914', 18, 55]} />
      <ambientLight intensity={0.28} color="#8aa4d8" />
      <directionalLight position={[-4, 5, 7]} intensity={2.8} color="#ffe4a0" />
      <Stars radius={70} depth={35} count={1100} factor={3} saturation={0} fade speed={reducedMotion ? 0 : 0.22} />
      <Moon reducedMotion={reducedMotion} />
    </>
  )
}
