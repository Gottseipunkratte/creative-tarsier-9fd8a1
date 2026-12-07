import { useEffect, useRef, useState } from 'react'

export function useWebSocket(onEvent?: (event: { type: string; payload?: unknown }) => void) {
  const [connected, setConnected] = useState(false)
  const handler = useRef(onEvent)
  handler.current = onEvent

  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${protocol}://${window.location.host}/ws`)
    ws.onopen = () => setConnected(true)
    ws.onclose = () => setConnected(false)
    ws.onerror = () => setConnected(false)
    ws.onmessage = (message) => {
      try {
        const data = JSON.parse(message.data)
        handler.current?.(data)
      } catch {
        /* ignore */
      }
    }
    return () => ws.close()
  }, [])

  return { connected }
}