import * as THREE from 'three'

export function mulberry32(seed) {
  return function random() {
    let value = seed += 0x6D2B79F5
    value = Math.imul(value ^ value >>> 15, value | 1)
    value ^= value + Math.imul(value ^ value >>> 7, value | 61)
    return ((value ^ value >>> 14) >>> 0) / 4294967296
  }
}

export function sceneTime(clock) {
  return clock.elapsedTime
}

export function makeMoonTexture() {
  const random = mulberry32(2046)
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 256
  const context = canvas.getContext('2d')
  const gradient = context.createLinearGradient(0, 0, 512, 256)
  gradient.addColorStop(0, '#fff0b7')
  gradient.addColorStop(0.5, '#d7c48f')
  gradient.addColorStop(1, '#8b805f')
  context.fillStyle = gradient
  context.fillRect(0, 0, 512, 256)

  for (let i = 0; i < 180; i += 1) {
    const x = random() * 512
    const y = random() * 256
    const radius = 2 + random() ** 2 * 24
    const crater = context.createRadialGradient(x - radius * 0.25, y - radius * 0.25, 0, x, y, radius)
    crater.addColorStop(0, `rgba(255,245,200,${0.08 + random() * 0.1})`)
    crater.addColorStop(0.55, `rgba(83,77,63,${0.12 + random() * 0.16})`)
    crater.addColorStop(1, 'rgba(60,58,52,0)')
    context.fillStyle = crater
    context.beginPath()
    context.arc(x, y, radius, 0, Math.PI * 2)
    context.fill()
  }

  const image = context.getImageData(0, 0, 512, 256)
  for (let i = 0; i < image.data.length; i += 4) {
    const grain = (random() - 0.5) * 13
    image.data[i] += grain
    image.data[i + 1] += grain
    image.data[i + 2] += grain
  }
  context.putImageData(image, 0, 0)
  const texture = new THREE.CanvasTexture(canvas)
  texture.colorSpace = THREE.SRGBColorSpace
  texture.wrapS = THREE.RepeatWrapping
  texture.anisotropy = 4
  return texture
}

export function makeParticlePositions(count, radius, seed) {
  const random = mulberry32(seed)
  const positions = new Float32Array(count * 3)
  for (let index = 0; index < count; index += 1) {
    const angle = random() * Math.PI * 2
    const distance = radius * (0.3 + random() * 0.7)
    positions[index * 3] = Math.cos(angle) * distance
    positions[index * 3 + 1] = (random() - 0.5) * radius
    positions[index * 3 + 2] = Math.sin(angle) * distance
  }
  return positions
}
