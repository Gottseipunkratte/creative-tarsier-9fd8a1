import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { Dashboard } from '../types'

type Notification = {
  id: number
  level: string
  title: string
  body: string
  is_read: boolean
}

export function DashboardPage({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<Dashboard | null>(null)
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([api.dashboard(), api.notifications.list()])
      .then(([dash, notes]) => {
        setData(dash)
        setNotifications(notes)
      })
      .catch(() => setError('Dashboard konnte nicht geladen werden.'))
  }, [refreshKey])

  if (error) return <div className="alert danger">{error}</div>
  if (!data) return <p className="muted">Lade Dashboard…</p>

  const noProvider = data.providers_enabled === 0
  const gpu = (data.system_resources.gpu || {
    available: false,
    message: 'nicht verfügbar',
    gpus: [],
  }) as { available: boolean; message: string; gpus: { name: string; gpu_util_percent: number; vram_used_mb: number; vram_total_mb: number }[] }
  const lastResults = (data.system_resources.last_results || []) as {
    id: number
    title: string
    summary: string
  }[]
  const recentErrors = (data.system_resources.recent_errors || []) as {
    id: number
    error?: string | null
    task_id?: number | null
  }[]

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Dashboard</h1>
          <p className="muted">Überblick über Firma, Queue, Ressourcen und Benachrichtigungen</p>
        </div>
      </div>

      {noProvider && (
        <div className="alert">
          Kein aktiver KI-Provider konfiguriert. Mitarbeiter können keine echten Aufgaben
          bearbeiten, bis unter „KI-Provider“ ein Anbieter eingerichtet ist. Es werden keine
          Antworten erfunden.
        </div>
      )}

      <div className="grid-stats">
        <div className="stat">
          <span className="muted">Mitarbeiter</span>
          <strong>
            {data.working_employees}/{data.active_employees}
          </strong>
          <span className="muted">aktiv arbeitend / aktiv</span>
        </div>
        <div className="stat">
          <span className="muted">Aufgaben offen</span>
          <strong>{data.open_tasks}</strong>
          <span className="muted">
            {data.completed_tasks} abgeschlossen · {data.failed_tasks} fehlgeschlagen
          </span>
        </div>
        <div className="stat">
          <span className="muted">Queue</span>
          <strong>
            {data.running_jobs}/{data.queued_jobs}
          </strong>
          <span className="muted">laufend / wartend</span>
        </div>
        <div className="stat">
          <span className="muted">Echte KI-Kosten heute</span>
          <strong>${data.real_cost_usd_today.toFixed(4)}</strong>
          <span className="muted">virtuell (API): {data.virtual_cost_today.toFixed(2)}</span>
        </div>
      </div>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Systemressourcen</h2>
        <div className="row">
          <span className="badge">CPU {data.system_resources.cpu_percent}%</span>
          <span className="badge">
            RAM {data.system_resources.ram_used_gb}/{data.system_resources.ram_total_gb} GB
          </span>
          <span className="badge">Festplatte frei {data.system_resources.disk_free_gb} GB</span>
          <span className="badge">Tokens heute {data.tokens_today}</span>
          <span className={`badge ${data.emergency_stop ? 'danger' : 'ok'}`}>
            {data.emergency_stop ? 'Not-Aus an' : 'Betrieb normal'}
          </span>
          <span className="badge">
            Ungelesen {Number(data.system_resources.unread_notifications || 0)}
          </span>
        </div>
        <div className="row">
          {gpu.available && gpu.gpus.length > 0 ? (
            gpu.gpus.map((g) => (
              <span className="badge" key={g.name}>
                GPU {g.name}: {g.gpu_util_percent}% · VRAM {g.vram_used_mb}/{g.vram_total_mb} MB
              </span>
            ))
          ) : (
            <span className="badge">GPU/VRAM: {gpu.message || 'nicht verfügbar'}</span>
          )}
        </div>
      </div>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Letzte Ergebnisse</h2>
        {lastResults.map((r) => (
          <div key={r.id}>
            <strong>#{r.id} {r.title}</strong>
            <div className="muted">{r.summary || '—'}</div>
          </div>
        ))}
        {lastResults.length === 0 && <p className="muted">Noch keine abgeschlossenen Aufgaben.</p>}
      </div>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Fehler</h2>
        {recentErrors.map((e) => (
          <div key={e.id} className="muted">
            Job #{e.id}
            {e.task_id ? ` / Aufgabe #${e.task_id}` : ''}: {e.error || 'unbekannt'}
          </div>
        ))}
        {recentErrors.length === 0 && <p className="muted">Keine aktuellen Fehler.</p>}
      </div>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Benachrichtigungen</h2>
        {notifications.slice(0, 8).map((n) => (
          <div key={n.id} className="row" style={{ justifyContent: 'space-between' }}>
            <div>
              <span className="badge">{n.level}</span> <strong>{n.title}</strong>
              <div className="muted">{n.body}</div>
            </div>
            {!n.is_read && (
              <button className="btn" type="button" onClick={() => api.notifications.markRead(n.id)}>
                Gelesen
              </button>
            )}
          </div>
        ))}
        {notifications.length === 0 && <p className="muted">Keine Benachrichtigungen.</p>}
      </div>
    </div>
  )
}
