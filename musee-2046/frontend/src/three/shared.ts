// Générateur pseudo-aléatoire déterministe : les scènes sont identiques à chaque visite.
export function mulberry32(seed: number) {
  let state = seed;
  return function random() {
    state += 0x6d2b79f5;
    let value = state;
    value = Math.imul(value ^ (value >>> 15), value | 1);
    value ^= value + Math.imul(value ^ (value >>> 7), value | 61);
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
  };
}

export function makeParticlePositions(count: number, radius: number, seed: number) {
  const random = mulberry32(seed);
  const positions = new Float32Array(count * 3);
  for (let index = 0; index < count; index += 1) {
    const angle = random() * Math.PI * 2;
    const distance = radius * (0.3 + random() * 0.7);
    positions[index * 3] = Math.cos(angle) * distance;
    positions[index * 3 + 1] = (random() - 0.5) * radius;
    positions[index * 3 + 2] = Math.sin(angle) * distance;
  }
  return positions;
}
