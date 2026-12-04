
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
