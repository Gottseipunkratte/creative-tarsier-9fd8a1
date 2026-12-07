import { useEffect, useState } from 'react'
import { api, formatApiError } from '../api/client'
import type { ActionLog } from '../types'

export function LogsPage({ refreshKey }: { refreshKey: number }) {
  const [logs, setLogs] = useState<ActionLog[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.system
      .logs()
      .then(setLogs)
      .catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Aktionsprotokoll</h1>
          <p className="muted">Alle relevanten System- und Nutzeraktionen</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}
      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>Zeit</th>
              <th>Akteur</th>
              <th>Aktion</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id}>
                <td>{new Date(log.created_at).toLocaleString('de-DE')}</td>
                <td>
                  {log.actor_type}
                  {log.actor_id ? `:${log.actor_id}` : ''}
                </td>
                <td>{log.action}</td>
                <td>
                  <code style={{ fontSize: '0.8rem' }}>{JSON.stringify(log.details)}</code>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}