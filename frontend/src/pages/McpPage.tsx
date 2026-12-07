import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, formatApiError } from '../api/client'

export function McpPage({ refreshKey }: { refreshKey: number }) {
  const [servers, setServers] = useState<
    { id: number; name: string; transport: string; endpoint: string; is_enabled: boolean }[]
  >([])
  const [name, setName] = useState('')
  const [endpoint, setEndpoint] = useState('http://127.0.0.1:8765/mcp')
  const [error, setError] = useState<string | null>(null)

  const load = () => api.mcp.list().then(setServers)

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  const onCreate = async (event: FormEvent) => {
    event.preventDefault()
    try {
      await api.mcp.create({ name, endpoint, transport: 'http', is_enabled: true })
      setName('')
      await load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>MCP-Server</h1>
          <p className="muted">Externe MCP-Endpunkte anbinden (HTTP JSON-RPC)</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}
      <form className="panel stack" onSubmit={onCreate}>
        <div className="form-grid">
          <label>
            Name
            <input required value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <label>
            Endpoint
            <input required value={endpoint} onChange={(e) => setEndpoint(e.target.value)} />
          </label>
        </div>
        <button className="btn btn-primary" type="submit">
          Speichern
        </button>
      </form>
      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Transport</th>
              <th>Endpoint</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {servers.map((server) => (
              <tr key={server.id}>
                <td>{server.name}</td>
                <td>{server.transport}</td>
                <td>{server.endpoint}</td>
                <td>
                  <button
                    className="btn"
                    type="button"
                    onClick={async () => {
                      await api.mcp.remove(server.id)
                      await load()
                    }}
                  >
                    Löschen
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}