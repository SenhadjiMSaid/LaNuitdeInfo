/** Reading pages (achievement, visit, quiz, guide) hide the 3D scene and scroll like a document. */
export function isReadingPage(pathname: string): boolean {
  return /^\/(expo|visite|quiz)\//.test(pathname) || /^\/parcours\/?$/.test(pathname);
}
