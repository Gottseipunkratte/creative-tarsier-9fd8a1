import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, formatApiError } from '../api/client'
import type { Provider } from '../types'

export function ProvidersPage({ refreshKey }: { refreshKey: number }) {
  const [providers, setProviders] = useState<Provider[]>([])
  const [types, setTypes] = useState<{ type: string; label: string }[]>([])
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<string | null>(null)
  const [form, setForm] = useState({
    name: '',
    provider_type: 'openai_compatible',
    base_url: '',
    api_key: '',
  })

  const load = async () => {
    const [list, typeList] = await Promise.all([api.providers.list(), api.providers.types()])
    setProviders(list)
    setTypes(typeList)
  }

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  const onCreate = async (event: FormEvent) => {
    event.preventDefault()
    setError(null)
    setInfo(null)
    try {
      await api.providers.create({
        name: form.name,
        provider_type: form.provider_type,
        base_url: form.base_url || null,
        api_key: form.api_key || null,
        is_enabled: true,
      })
      setForm({ name: '', provider_type: form.provider_type, base_url: '', api_key: '' })
      await load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>KI-Provider</h1>
          <p className="muted">Einheitliche Anbindung – Schlüssel verschlüsselt gespeichert</p>
        </div>
      </div>

      {providers.length === 0 && (
        <div className="alert">
          Noch kein Provider konfiguriert. Ohne Provider werden keine KI-Antworten erzeugt.
          Bitte OpenAI, Anthropic, Gemini, xAI, Ollama, LM Studio oder einen OpenAI-kompatiblen
          Endpunkt hinterlegen.
        </div>
      )}
      {error && <div className="alert danger">{error}</div>}
      {info && <div className="alert">{info}</div>}

      <form className="panel stack" onSubmit={onCreate}>
        <div className="form-grid">
          <label>
            Name
            <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </label>
          <label>
            Typ
            <select
              value={form.provider_type}
              onChange={(e) => setForm({ ...form, provider_type: e.target.value })}
            >
              {types.map((type) => (
                <option key={type.type} value={type.type}>
                  {type.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Base-URL (optional)
            <input
              value={form.base_url}
              onChange={(e) => setForm({ ...form, base_url: e.target.value })}
              placeholder="https://api.openai.com/v1"
            />
          </label>
          <label>
            API-Schlüssel
            <input
              type="password"
              value={form.api_key}
              onChange={(e) => setForm({ ...form, api_key: e.target.value })}
              placeholder="wird verschlüsselt gespeichert"
            />
          </label>
        </div>
        <button className="btn btn-primary" type="submit">
          Provider speichern
        </button>
      </form>

      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Typ</th>
              <th>Status</th>
              <th>Schlüssel</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {providers.map((provider) => (
              <tr key={provider.id}>
                <td>{provider.name}</td>
                <td>{provider.provider_type}</td>
                <td>
                  <span className={`badge ${provider.is_enabled ? 'ok' : 'warn'}`}>
                    {provider.is_enabled ? 'aktiv' : 'deaktiviert'}
                  </span>
                </td>
                <td>
                  {provider.has_api_key ? (
                    <span className="badge ok">gesetzt</span>
                  ) : (
                    <span className="badge warn">fehlt</span>
                  )}
                </td>
                <td className="row">
                  <button
                    className="btn"
                    type="button"
                    onClick={async () => {
                      const result = await api.providers.test(provider.id)
                      setInfo(result.ok ? `OK: ${result.message}` : `Fehler: ${result.message}`)
                    }}
                  >
                    Testen
                  </button>
                  <button
                    className="btn"
                    type="button"
                    onClick={async () => {
                      await api.providers.update(provider.id, { is_enabled: !provider.is_enabled })
                      await load()
                    }}
                  >
                    {provider.is_enabled ? 'Deaktivieren' : 'Aktivieren'}
                  </button>
                  <button
                    className="btn"
                    type="button"
                    onClick={async () => {
                      await api.providers.remove(provider.id)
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