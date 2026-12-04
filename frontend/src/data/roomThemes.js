export const ROOM_THEMES = {
  'room-health': { couleur: '#ff8fa3', forme: 'icosaedre' },
  'room-minds': { couleur: '#c7a0ff', forme: 'dodecaedre' },
  'room-daily': { couleur: '#f2a65a', forme: 'octaedre' },
  'room-planet': { couleur: '#80d8a4', forme: 'sphere' },
  'room-power': { couleur: '#ffd166', forme: 'tore' },
  'room-cities': { couleur: '#82b7ff', forme: 'prisme' },
  'room-cosmos': { couleur: '#a9b7ff', forme: 'tore-noue' },
  'room-ocean': { couleur: '#62d6e8', forme: 'tetraedre' },
}

export function getRoomTheme(roomId) {
  return ROOM_THEMES[roomId] ?? { couleur: '#82b7ff', forme: 'icosaedre' }
}
