import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, formatApiError } from '../api/client'
import type { Department } from '../types'

export function DepartmentsPage({ refreshKey }: { refreshKey: number }) {
  const [items, setItems] = useState<Department[]>([])
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [error, setError] = useState<string | null>(null)

  const load = () => api.departments.list().then(setItems)

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  const onCreate = async (event: FormEvent) => {
    event.preventDefault()
    try {
      await api.departments.create({ name, description })
      setName('')
      setDescription('')
      await load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Abteilungen</h1>
          <p className="muted">Firmenstruktur verwalten</p>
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
            Beschreibung
            <input value={description} onChange={(e) => setDescription(e.target.value)} />
          </label>
        </div>
        <button className="btn btn-primary" type="submit">
          Abteilung anlegen
        </button>
      </form>
      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Beschreibung</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <td>{item.name}</td>
                <td>{item.description}</td>
                <td>
                  <button
                    className="btn"
                    type="button"
                    onClick={async () => {
                      await api.departments.remove(item.id)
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