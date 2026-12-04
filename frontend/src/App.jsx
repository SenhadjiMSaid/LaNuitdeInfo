import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { AnimatePresence } from 'framer-motion'
import { BrowserRouter, Route, Routes, useLocation } from 'react-router'
import AppHeader from './components/AppHeader.jsx'
import LoadingScreen from './components/LoadingScreen.jsx'
import Intro from './components/Intro.jsx'
import HomePage from './pages/HomePage.jsx'
import RoomPage from './pages/RoomPage.jsx'
import ExpoPage from './pages/ExpoPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import { useMuseumData } from './hooks/useMuseumData.js'
import { useAccessibilityPrefs } from './hooks/useAccessibilityPrefs.js'

const SceneCanvas = lazy(() => import('./three/SceneCanvas.jsx'))

function MuseumApp() {
  const location = useLocation()
  const { data, loading, error, retry } = useMuseumData()
  const preferences = useAccessibilityPrefs()
  const sceneHtmlPortal = useRef(null)
  const [introStatus, setIntroStatus] = useState(location.pathname === '/' ? 'waiting' : 'done')
  const [statusFilter, setStatusFilter] = useState('all')

  const finishDive = useCallback(() => setIntroStatus('done'), [])

  useEffect(() => {
    if (preferences.simpleMode && introStatus === 'diving') setIntroStatus('done')
  }, [preferences.simpleMode, introStatus])

  function enterMuseum(skip = false) {
    if (skip || preferences.simpleMode || preferences.systemReduced) {
      setIntroStatus('done')
      return
    }
    setIntroStatus('diving')
  }

  const showIntro = introStatus !== 'done' && location.pathname === '/' && Boolean(data) && !preferences.simpleMode
  const expoActive = location.pathname.startsWith('/expo/')
  const sharedFilters = { statusFilter, onStatusFilterChange: setStatusFilter }

  return (
    <div className={`museum-shell ${preferences.simpleMode ? 'is-simple' : 'is-immersive'} ${expoActive ? 'is-expo' : ''}`}>
      <a className="skip-link" href="#contenu">Aller au contenu</a>
      <AppHeader
        museeName={data?.museum?.name}
        startYear={data?.museum?.start_year}
        endYear={data?.museum?.end_year}
        simpleMode={preferences.simpleMode}
        onSimpleMode={preferences.setSimpleMode}
        largeText={preferences.largeText}
        onLargeText={preferences.setLargeText}
      />

      {data && !preferences.simpleMode && (
        <Suspense fallback={<div className="scene-layer"><div className="scene-fallback" aria-hidden="true"><span /></div></div>}>
          <SceneCanvas
            data={data}
            introStatus={introStatus}
            onDiveComplete={finishDive}
            reducedMotion={preferences.systemReduced}
            htmlPortal={sceneHtmlPortal}
            {...sharedFilters}
          />
        </Suspense>
      )}

      <div
        ref={sceneHtmlPortal}
        className={`scene-html-layer ${expoActive ? 'scene-is-hidden' : ''}`}
        inert={expoActive ? true : undefined}
        aria-hidden={expoActive ? 'true' : undefined}
      />

      <AnimatePresence mode="wait" initial={false}>
        {showIntro ? (
          <Intro
            key="introduction"
            recit={data.museum.recit ?? data.museum.description}
            perspectiveYear={data.museum.perspective_year}
            diving={introStatus === 'diving'}
            reducedMotion={preferences.systemReduced}
            onEnter={() => enterMuseum(false)}
            onSkip={() => enterMuseum(true)}
          />
        ) : (
          <Routes location={location} key={location.pathname}>
            <Route path="/" element={<HomePage data={data} simpleMode={preferences.simpleMode} {...sharedFilters} />} />
            <Route path="/index.html" element={<HomePage data={data} simpleMode={preferences.simpleMode} {...sharedFilters} />} />
            <Route path="/salle/:id" element={<RoomPage data={data} simpleMode={preferences.simpleMode} {...sharedFilters} />} />
            <Route path="/expo/:id" element={<ExpoPage data={data} simpleMode={preferences.simpleMode} />} />
            <Route path="*" element={<NotFoundPage data={data} />} />
          </Routes>
        )}
      </AnimatePresence>

      {(loading || error) && <LoadingScreen error={error} onRetry={retry} />}
      <div className="sr-only" role="status" aria-live="polite">
        {preferences.simpleMode ? 'Mode simple activé. La scène 3D est désactivée.' : 'Mode immersif activé.'}
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <MuseumApp />
    </BrowserRouter>
  )
}
