import { useEffect, useState, type FormEvent } from 'react'
import { api, formatApiError } from '../api/client'

type Entry = {
  id: number
  title: string
  body: string
  category: string
  tags: string[]
  source_type: string
  is_personal: boolean
}

export function BrainPage({ refreshKey }: { refreshKey: number }) {
  const [entries, setEntries] = useState<Entry[]>([])
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<Entry[] | null>(null)
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [category, setCategory] = useState('allgemein')
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    api.brain
      .list()
      .then((rows) => setEntries(rows as Entry[]))
      .catch((err) => setError(formatApiError(err)))
  }

  useEffect(() => {
    load()
  }, [refreshKey])

  const onSearch = async (event: FormEvent) => {
    event.preventDefault()
    try {
      const found = await api.brain.search(query)
      setResults(found as Entry[])
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  const onCreate = async (event: FormEvent) => {
    event.preventDefault()
    try {
      await api.brain.create({ title, body, category, tags: [category] })
      setTitle('')
      setBody('')
      setResults(null)
      load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Second Brain</h1>
          <p className="muted">Volltextsuche (FTS5) ohne KI – persistent in SQLite</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}

      <form className="panel row" onSubmit={onSearch}>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Suche (funktioniert ohne KI)…"
          style={{ flex: 1 }}
        />
        <button className="btn btn-accent" type="submit">
          Suchen
        </button>
      </form>

      <form className="panel stack" onSubmit={onCreate}>
        <h2 style={{ margin: 0 }}>Neuer Eintrag</h2>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Titel" required />
        <textarea value={body} onChange={(e) => setBody(e.target.value)} placeholder="Inhalt" rows={3} />
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="allgemein">Allgemein</option>
          <option value="entscheidung">Entscheidung</option>
          <option value="protokoll">Protokoll</option>
          <option value="fehler">Fehler+Lösung</option>
          <option value="personal">Persönlich</option>
          <option value="bericht">Bericht</option>
        </select>
        <button className="btn btn-accent" type="submit">
          Speichern
        </button>
      </form>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>{results ? `Treffer (${results.length})` : 'Einträge'}</h2>
        {(results ?? entries).map((entry) => (
          <div key={entry.id} className="stack" style={{ gap: '0.25rem' }}>
            <strong>
              {entry.title}{' '}
              <span className="badge">{entry.category}</span>{' '}
              <span className="badge">{entry.source_type}</span>
            </strong>
            <span className="muted">{entry.body.slice(0, 240)}</span>
          </div>
        ))}
        {(results ?? entries).length === 0 && <p className="muted">Keine Einträge.</p>}
      </div>
    </div>
  )
}
