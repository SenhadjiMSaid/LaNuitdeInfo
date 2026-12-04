import { useCallback, useEffect, useState } from 'react'
import { getRoomTheme } from '../data/roomThemes.js'

export function useMuseumData() {
  const [state, setState] = useState({ data: null, loading: true, error: '' })
  const [attempt, setAttempt] = useState(0)

  const retry = useCallback(() => {
    setState((current) => ({ ...current, loading: true, error: '' }))
    setAttempt((value) => value + 1)
  }, [])

  useEffect(() => {
    const controller = new AbortController()

    async function loadMuseum() {
      try {
        const response = await fetch('/data/expositions.json', {
          signal: controller.signal,
          headers: { Accept: 'application/json' },
        })
        if (!response.ok) throw new Error(`HTTP ${response.status}`)
        const rawData = await response.json()
        if (
          !rawData?.museum
          || !Array.isArray(rawData.domains)
          || !Array.isArray(rawData.rooms)
          || !Array.isArray(rawData.achievements)
        ) {
          throw new Error('Format de données invalide')
        }

        const achievements = [...rawData.achievements].sort((a, b) => a.year - b.year || a.id.localeCompare(b.id))
        const rooms = [...rawData.rooms]
          .sort((a, b) => a.order - b.order)
          .map((room) => ({
            ...room,
            ...getRoomTheme(room.id),
            image: achievements.find((achievement) => achievement.room_id === room.id)?.image ?? '',
          }))
        const data = { ...rawData, rooms, achievements }
        setState({ data, loading: false, error: '' })
      } catch (error) {
        if (error.name === 'AbortError') return
        setState({ data: null, loading: false, error: 'Les archives n’ont pas pu être ouvertes.' })
      }
    }

    loadMuseum()
    return () => controller.abort()
  }, [attempt])

  return { ...state, retry }
}
