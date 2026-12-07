import { useEffect, useState } from 'react'
import { api, formatApiError } from '../api/client'
import type { Employee } from '../types'

export function ToolsPage({ refreshKey }: { refreshKey: number }) {
  const [tools, setTools] = useState<
    { name: string; description: string; permission: string; dangerous: boolean }[]
  >([])
  const [approvals, setApprovals] = useState<
    {
      id: number
      employee_id: number
      tool_name: string
      arguments: Record<string, unknown>
      reason: string
      status: string
    }[]
  >([])
  const [employees, setEmployees] = useState<Employee[]>([])
  const [employeeId, setEmployeeId] = useState('')
  const [toolName, setToolName] = useState('files.write')
  const [path, setPath] = useState('demo.txt')
  const [content, setContent] = useState('Hallo aus dem Tool-Panel')
  const [result, setResult] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [entries, setEntries] = useState<{ name: string; type: string }[]>([])

  const load = async () => {
    const [toolList, approvalList, emps] = await Promise.all([
      api.tools.list(),
      api.tools.approvals(),
      api.employees.list(),
    ])
    setTools(toolList)
    setApprovals(approvalList)
    setEmployees(emps)
  }

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Werkzeuge & Freigaben</h1>
          <p className="muted">Tool-Registry, Sandbox-Aktionen und Freigabepflicht</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}
      {result && <div className="alert">{result}</div>}

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Tool manuell ausführen</h2>
        <div className="form-grid">
          <label>
            Mitarbeiter
            <select value={employeeId} onChange={(e) => setEmployeeId(e.target.value)}>
              <option value="">—</option>
              {employees.map((employee) => (
                <option key={employee.id} value={employee.id}>
                  {employee.first_name} {employee.last_name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Tool
            <select value={toolName} onChange={(e) => setToolName(e.target.value)}>
              {tools.map((tool) => (
                <option key={tool.name} value={tool.name}>
                  {tool.name}
                  {tool.dangerous ? ' (Freigabe)' : ''}
                </option>
              ))}
            </select>
          </label>
          <label>
            Pfad
            <input value={path} onChange={(e) => setPath(e.target.value)} />
          </label>
          <label>
            Inhalt
            <input value={content} onChange={(e) => setContent(e.target.value)} />
          </label>
        </div>
        <div className="row">
          <button
            className="btn btn-primary"
            type="button"
            onClick={async () => {
              if (!employeeId) return
              const args: Record<string, unknown> = { path }
              if (toolName.startsWith('files.write') || toolName.startsWith('docs.')) {
                args.content = content
                args.title = 'Demo'
                args.paragraphs = [content]
              }
              if (toolName === 'terminal.run') {
                args.command = content || 'echo ok'
              }
              const response = await api.tools.invoke({
                employee_id: Number(employeeId),
                tool_name: toolName,
                arguments: args,
              })
              setResult(JSON.stringify(response))
              await load()
              if (response.ok) {
                try {
                  const listing = await api.files.list(Number(employeeId), '.')
                  setEntries(listing.entries || [])
                } catch {
                  /* ignore */
                }
              }
            }}
          >
            Ausführen
          </button>
          <button
            className="btn"
            type="button"
            onClick={async () => {
              if (!employeeId) return
              const listing = await api.files.list(Number(employeeId), '.')
              setEntries(listing.entries || [])
            }}
          >
            Arbeitsbereich anzeigen
          </button>
        </div>
        {entries.length > 0 && (
          <div>
            {entries.map((entry) => (
              <span key={entry.name} className="badge" style={{ marginRight: 6 }}>
                {entry.type}: {entry.name}
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="panel">
        <h2>Offene Freigaben</h2>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Mitarbeiter</th>
              <th>Tool</th>
              <th>Grund</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {approvals.map((approval) => (
              <tr key={approval.id}>
                <td>{approval.id}</td>
                <td>#{approval.employee_id}</td>
                <td>
                  <span className="badge warn">{approval.tool_name}</span>
                </td>
                <td>{approval.reason}</td>
                <td className="row">
                  <button
                    className="btn btn-primary"
                    type="button"
                    onClick={async () => {
                      await api.tools.decide(approval.id, true)
                      await load()
                    }}
                  >
                    Freigeben
                  </button>
                  <button
                    className="btn btn-danger"
                    type="button"
                    onClick={async () => {
                      await api.tools.decide(approval.id, false, 'abgelehnt')
                      await load()
                    }}
                  >
                    Ablehnen
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel">
        <h2>Registrierte Tools</h2>
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Beschreibung</th>
              <th>Recht</th>
              <th>Gefährlich</th>
            </tr>
          </thead>
          <tbody>
            {tools.map((tool) => (
              <tr key={tool.name}>
                <td>{tool.name}</td>
                <td>{tool.description}</td>
                <td>{tool.permission}</td>
                <td>{tool.dangerous ? 'ja' : 'nein'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}