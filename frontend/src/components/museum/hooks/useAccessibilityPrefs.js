import { useEffect, useState } from 'react'
const MODE_KEY = 'musee-2046-mode-simple'
const TEXT_KEY = 'musee-2046-grand-texte'
function read(key) { try { const value = localStorage.getItem(key); return value === null ? null : value === 'true' } catch { return null } }
function save(key, value) { try { localStorage.setItem(key, String(value)) } catch {} }
function detectWebGL() {
  try { const canvas = document.createElement('canvas'); const context = canvas.getContext('webgl2'); if (!context) return false; context.getExtension('WEBGL_lose_context')?.loseContext(); return true } catch { return false }
}
export function useAccessibilityPrefs() {
  const [ready, setReady] = useState(false)
  const [systemReduced, setSystemReduced] = useState(false)
  const [simpleMode, updateSimple] = useState(false)
  const [largeText, updateLarge] = useState(false)
  useEffect(() => {
    const query = matchMedia('(prefers-reduced-motion: reduce)'); const webgl = detectWebGL()
    setSystemReduced(query.matches); updateSimple(!webgl || (read(MODE_KEY) ?? query.matches)); updateLarge(read(TEXT_KEY) ?? false); setReady(true)
    const change = event => { setSystemReduced(event.matches); if (event.matches) updateSimple(true) }
    query.addEventListener('change', change); return () => query.removeEventListener('change', change)
  }, [])
  return { ready, systemReduced, simpleMode, largeText,
    setSimpleMode(value) { updateSimple(value); save(MODE_KEY, value) },
    setLargeText(value) { updateLarge(value); save(TEXT_KEY, value) },
  }
}
