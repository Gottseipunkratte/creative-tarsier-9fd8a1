import { useEffect } from 'react'

/** Browser-/Tauri-Desktop-Benachrichtigungen für wichtige Events. */
export function useDesktopNotifications(enabled = true) {
  useEffect(() => {
    if (!enabled || typeof window === 'undefined' || !('Notification' in window)) return
    if (Notification.permission === 'default') {
      Notification.requestPermission().catch(() => undefined)
    }
  }, [enabled])
}

export function notifyDesktop(title: string, body?: string) {
  if (typeof window === 'undefined' || !('Notification' in window)) return
  if (Notification.permission !== 'granted') return
  try {
    new Notification(title, { body: body || '', silent: false })
  } catch {
    /* Tauri/WebView ohne Notification-Support */
  }
}
