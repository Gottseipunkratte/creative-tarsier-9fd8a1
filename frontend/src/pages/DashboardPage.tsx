import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { Dashboard } from '../types'

export function DashboardPage({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<Dashboard | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .dashboard()
      .then(setData)
      .catch(() => setError('Dashboard konnte nicht geladen werden.'))
  }, [refreshKey])

  if (error) return <div className="alert danger">{error}</div>
  if (!data) return <p className="muted">Lade Dashboard…</p>

  const noProvider = data.providers_enabled === 0

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Dashboard</h1>
          <p className="muted">Überblick über Firma, Queue und Kosten</p>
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
          <span className="muted">{data.completed_tasks} abgeschlossen</span>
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
          <span className="muted">virtuell: {data.virtual_cost_today.toFixed(2)}</span>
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
        </div>
      </div>
    </div>
  )
}