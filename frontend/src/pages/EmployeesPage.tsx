import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, formatApiError } from '../api/client'
import type { Department, Employee, Provider } from '../types'

const PERMISSION_KEYS = [
  'files.read',
  'files.write',
  'code.execute',
  'git',
  'web.search',
  'messenger',
  'approve.required',
]

export function EmployeesPage({ refreshKey }: { refreshKey: number }) {
  const [employees, setEmployees] = useState<Employee[]>([])
  const [departments, setDepartments] = useState<Department[]>([])
  const [providers, setProviders] = useState<Provider[]>([])
  const [selected, setSelected] = useState<Employee | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [form, setForm] = useState({
    first_name: '',
    last_name: '',
    position: '',
    personality: '',
    department_id: '',
    provider_id: '',
    model_name: '',
    system_prompt: '',
  })

  const load = async () => {
    const [emps, deps, provs] = await Promise.all([
      api.employees.list(),
      api.departments.list(),
      api.providers.list(),
    ])
    setEmployees(emps)
    setDepartments(deps)
    setProviders(provs)
  }

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  const onCreate = async (event: FormEvent) => {
    event.preventDefault()
    setError(null)
    try {
      await api.employees.create({
        ...form,
        department_id: form.department_id ? Number(form.department_id) : null,
        provider_id: form.provider_id ? Number(form.provider_id) : null,
        model_name: form.model_name || null,
      })
      setForm({
        first_name: '',
        last_name: '',
        position: '',
        personality: '',
        department_id: '',
        provider_id: '',
        model_name: '',
        system_prompt: '',
      })
      await load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  const togglePermission = async (employee: Employee, key: string) => {
    const permissions = { ...employee.permissions, [key]: !employee.permissions[key] }
    await api.employees.update(employee.id, { permissions })
    await load()
    if (selected?.id === employee.id) {
      const updated = (await api.employees.list()).find((e) => e.id === employee.id) || null
      setSelected(updated)
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Mitarbeiter</h1>
          <p className="muted">Profile, Persönlichkeit, Modell und Rechte</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}

      <form className="panel stack" onSubmit={onCreate}>
        <h2 style={{ margin: 0 }}>Neuen Mitarbeiter einstellen</h2>
        <div className="form-grid">
          <label>
            Vorname
            <input
              required
              value={form.first_name}
              onChange={(e) => setForm({ ...form, first_name: e.target.value })}
            />
          </label>
          <label>
            Nachname
            <input
              required
              value={form.last_name}
              onChange={(e) => setForm({ ...form, last_name: e.target.value })}
            />
          </label>
          <label>
            Position
            <input value={form.position} onChange={(e) => setForm({ ...form, position: e.target.value })} />
          </label>
          <label>
            Persönlichkeit
            <input
              value={form.personality}
              onChange={(e) => setForm({ ...form, personality: e.target.value })}
            />
          </label>
          <label>
            Abteilung
            <select
              value={form.department_id}
              onChange={(e) => setForm({ ...form, department_id: e.target.value })}
            >
              <option value="">—</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            KI-Provider
            <select
              value={form.provider_id}
              onChange={(e) => setForm({ ...form, provider_id: e.target.value })}
            >
              <option value="">Kein Provider</option>
              {providers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Modell
            <input
              value={form.model_name}
              onChange={(e) => setForm({ ...form, model_name: e.target.value })}
              placeholder="z. B. gpt-4o-mini"
            />
          </label>
          <label>
            Systemprompt
            <input
              value={form.system_prompt}
              onChange={(e) => setForm({ ...form, system_prompt: e.target.value })}
            />
          </label>
        </div>
        <button className="btn btn-primary" type="submit">
          Einstellen
        </button>
      </form>

      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Position</th>
              <th>Status</th>
              <th>Modell</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {employees.map((employee) => (
              <tr key={employee.id}>
                <td>
                  {employee.first_name} {employee.last_name}
                </td>
                <td>{employee.position || '—'}</td>
                <td>
                  <span className="badge">{employee.work_status}</span>
                </td>
                <td>
                  {employee.model_name || (
                    <span className="badge warn">kein Modell</span>
                  )}
                </td>
                <td>
                  <button className="btn" type="button" onClick={() => setSelected(employee)}>
                    Profil
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selected && (
        <div className="panel stack">
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <h2 style={{ margin: 0 }}>
              {selected.first_name} {selected.last_name}
            </h2>
            <button className="btn" type="button" onClick={() => setSelected(null)}>
              Schließen
            </button>
          </div>
          <p className="muted">{selected.personality || 'Keine Persönlichkeit hinterlegt.'}</p>
          <p>{selected.system_prompt || 'Kein Systemprompt.'}</p>
          <div className="row">
            {selected.avatar_url && (
              <img
                src={selected.avatar_url}
                alt="Profilbild"
                width={64}
                height={64}
                style={{ borderRadius: 8, objectFit: 'cover' }}
              />
            )}
            <label className="btn">
              Profilbild hochladen
              <input
                type="file"
                accept="image/*"
                hidden
                onChange={async (e) => {
                  const file = e.target.files?.[0]
                  if (!file) return
                  const updated = await api.employees.uploadAvatar(selected.id, file)
                  setSelected(updated)
                  await load()
                }}
              />
            </label>
          </div>
          <div className="stack">
            <strong>Aussehen / Custom-Sprite</strong>
            <div className="form-grid">
              {(['body_color', 'hair_color', 'outfit_color', 'accent'] as const).map((key) => (
                <label key={key}>
                  {key}
                  <input
                    type="color"
                    value={(selected.sprite_config?.[key] as string) || '#4a90d9'}
                    onChange={async (e) => {
                      const sprite = {
                        body_color: '#4a90d9',
                        hair_color: '#2c1810',
                        outfit_color: '#2d6a4f',
                        accent: '#f4a261',
                        style: 'office',
                        appearance_notes: selected.appearance || '',
                        ...(selected.sprite_config || {}),
                        [key]: e.target.value,
                      }
                      const updated = await api.employees.updateSprite(selected.id, sprite)
                      setSelected(updated)
                      await load()
                    }}
                  />
                </label>
              ))}
            </div>
          </div>
          <div>
            <strong>Rechte</strong>
            <div className="row" style={{ marginTop: '0.5rem' }}>
              {PERMISSION_KEYS.map((key) => (
                <button
                  key={key}
                  type="button"
                  className={`btn ${selected.permissions[key] ? 'btn-primary' : ''}`}
                  onClick={() => togglePermission(selected, key)}
                >
                  {key}: {selected.permissions[key] ? 'an' : 'aus'}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}