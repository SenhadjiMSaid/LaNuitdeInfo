export const ROOM_THEMES = {
  'room-health': { couleur: 'var(--museum-room-health)' },
  'room-minds': { couleur: 'var(--museum-room-minds)' },
  'room-daily': { couleur: 'var(--museum-room-daily)' },
  'room-planet': { couleur: 'var(--museum-room-planet)' },
  'room-power': { couleur: 'var(--museum-room-power)' },
  'room-cities': { couleur: 'var(--museum-room-cities)' },
  'room-cosmos': { couleur: 'var(--museum-room-cosmos)' },
  'room-ocean': { couleur: 'var(--museum-room-ocean)' },
}
export function getRoomTheme(id) { return ROOM_THEMES[id] ?? ROOM_THEMES['room-cities'] }
