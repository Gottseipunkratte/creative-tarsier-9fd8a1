import { useEffect, useState } from 'react'
import { api, formatApiError } from '../api/client'

type BackupItem = {
  filename: string
  size_bytes: number
  modified_at?: string
}

export function BackupPage({ refreshKey }: { refreshKey: number }) {
  const [items, setItems] = useState<BackupItem[]>([])
  const [label, setLabel] = useState('')
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = () => {
    api.backup
      .list()
      .then(setItems)
      .catch((err) => setError(formatApiError(err)))
  }

  useEffect(() => {
    load()
  }, [refreshKey])

  const create = async () => {
    setBusy(true)
    setError(null)
    try {
      const result = await api.backup.create(label || undefined)
      setMessage(`Backup erstellt: ${result.filename}`)
      setLabel('')
      load()
    } catch (err) {
      setError(formatApiError(err))
    } finally {
      setBusy(false)
    }
  }

  const restore = async (filename: string) => {
    if (!window.confirm(`Backup „${filename}“ wirklich wiederherstellen?`)) return
    setBusy(true)
    setError(null)
    try {
      const result = await api.backup.restore(filename)
      setMessage(result.note || `Wiederhergestellt: ${result.restored}`)
      load()
    } catch (err) {
      setError(formatApiError(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Backup & Wiederherstellung</h1>
          <p className="muted">SQLite + Arbeitsbereiche – auch per CLI: scripts/backup_cli.py</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}
      {message && <div className="alert">{message}</div>}

      <div className="panel row">
        <input
          value={label}
          onChange={(e) => setLabel(e.target.value)}
          placeholder="optionales Label"
          style={{ flex: 1 }}
        />
        <button className="btn btn-accent" type="button" disabled={busy} onClick={create}>
          Backup erstellen
        </button>
      </div>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Vorhandene Backups</h2>
        {items.map((item) => (
          <div key={item.filename} className="row" style={{ justifyContent: 'space-between' }}>
            <div>
              <strong>{item.filename}</strong>
              <div className="muted">
                {(item.size_bytes / 1024).toFixed(1)} KB
                {item.modified_at ? ` · ${item.modified_at}` : ''}
              </div>
            </div>
            <button className="btn" type="button" disabled={busy} onClick={() => restore(item.filename)}>
              Wiederherstellen
            </button>
          </div>
        ))}
        {items.length === 0 && <p className="muted">Noch keine Backups.</p>}
      </div>
    </div>
  )
}
