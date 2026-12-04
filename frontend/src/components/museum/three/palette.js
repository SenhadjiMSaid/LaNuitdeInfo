export function museumColor(name) {
  const element = document.querySelector('.museum-shell')
  return element ? getComputedStyle(element).getPropertyValue('--museum-scene-' + name).trim() : ''
}
export function resolveRoomColor(color) {
  const element = document.querySelector('.museum-shell')
  const token = color.match(/^var\(([^)]+)\)$/)?.[1]
  return element && token ? getComputedStyle(element).getPropertyValue(token).trim() : color
}
