import { useEffect, useMemo, useState } from 'react'

const MODE_KEY = 'musee-2046-mode-simple'
const TEXT_KEY = 'musee-2046-grand-texte'

function readPreference(key) {
  try {
    const value = window.localStorage.getItem(key)
    return value === null ? null : value === 'true'
  } catch {
    return null
  }
}

function savePreference(key, value) {
  try {
    window.localStorage.setItem(key, String(value))
  } catch {
    // The preference still applies for this visit when storage is unavailable.
  }
}

function detectWebGL() {
  try {
    const canvas = document.createElement('canvas')
    const context = canvas.getContext('webgl2') || canvas.getContext('webgl')
    if (!context) return false
    context.getExtension('WEBGL_lose_context')?.loseContext()
    return true
  } catch {
    return false
  }
}

export function useAccessibilityPrefs() {
  const reducedMotionQuery = useMemo(() => window.matchMedia('(prefers-reduced-motion: reduce)'), [])
  const [systemReduced, setSystemReduced] = useState(reducedMotionQuery.matches)
  const [webglAvailable] = useState(detectWebGL)
  const [simpleMode, setSimpleModeState] = useState(() => {
    const stored = readPreference(MODE_KEY)
    return stored ?? (reducedMotionQuery.matches || !detectWebGL())
  })
  const [largeText, setLargeTextState] = useState(() => readPreference(TEXT_KEY) ?? false)

  useEffect(() => {
    const onChange = (event) => {
      setSystemReduced(event.matches)
      if (event.matches) setSimpleMode(true)
    }
    reducedMotionQuery.addEventListener('change', onChange)
    return () => reducedMotionQuery.removeEventListener('change', onChange)
  }, [reducedMotionQuery])

  useEffect(() => {
    document.documentElement.classList.toggle('large-text', largeText)
  }, [largeText])

  function setSimpleMode(value) {
    setSimpleModeState(value)
    savePreference(MODE_KEY, value)
  }

  function setLargeText(value) {
    setLargeTextState(value)
    savePreference(TEXT_KEY, value)
  }

  return { simpleMode, setSimpleMode, largeText, setLargeText, systemReduced, webglAvailable }
}
