import catalog from './catalog.json';
export const museumData = {
  ...catalog,
  rooms: [...catalog.rooms].sort((a, b) => a.order - b.order).map(room => ({ ...room, couleur: `var(--museum-${room.id})` })),
  achievements: [...catalog.achievements].sort((a, b) => a.year - b.year || a.id.localeCompare(b.id)),
};
export function museumMeta(title: string, description: string) {
  return { meta: [
    { title }, { name: 'description', content: description },
    { property: 'og:title', content: title }, { property: 'og:description', content: description },
    { property: 'og:type', content: 'website' }, { name: 'twitter:card', content: 'summary_large_image' },
  ] };
}
