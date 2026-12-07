import { useEffect, useState, type FormEvent } from 'react'
import { api, formatApiError } from '../api/client'

type Summary = {
  enabled: boolean
  balance: number
  company_level: number
  satisfaction: number
  by_type: Record<string, number>
  note: string
}

type Ledger = {
  id: number
  entry_type: string
  amount: number
  description: string
}

export function EconomyPage({ refreshKey }: { refreshKey: number }) {
  const [summary, setSummary] = useState<Summary | null>(null)
  const [ledger, setLedger] = useState<Ledger[]>([])
  const [amount, setAmount] = useState('1000')
  const [description, setDescription] = useState('Einnahme')
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    Promise.all([api.economy.summary(), api.economy.ledger()])
      .then(([s, l]) => {
        setSummary(s)
        setLedger(l)
      })
      .catch((err) => setError(formatApiError(err)))
  }

  useEffect(() => {
    load()
  }, [refreshKey])

  const toggle = async () => {
    if (!summary) return
    await api.economy.setEnabled(!summary.enabled)
    load()
  }

  const onIncome = async (event: FormEvent) => {
    event.preventDefault()
    try {
      await api.economy.addLedger({
        entry_type: 'income',
        amount: Number(amount),
        description,
      })
      load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Virtuelle Wirtschaft</h1>
          <p className="muted">Komplett abschaltbar – getrennt von echten API-Kosten</p>
        </div>
        <button className="btn btn-accent" type="button" onClick={toggle}>
          {summary?.enabled ? 'Wirtschaft deaktivieren' : 'Wirtschaft aktivieren'}
        </button>
      </div>
      {error && <div className="alert danger">{error}</div>}
      {!summary ? (
        <p className="muted">Lade…</p>
      ) : (
        <>
          <div className="grid-stats">
            <div className="stat">
              <span className="muted">Status</span>
              <strong>{summary.enabled ? 'aktiv' : 'aus'}</strong>
            </div>
            <div className="stat">
              <span className="muted">Kontostand</span>
              <strong>{summary.balance.toFixed(2)}</strong>
            </div>
            <div className="stat">
              <span className="muted">Firmenlevel</span>
              <strong>{summary.company_level}</strong>
            </div>
            <div className="stat">
              <span className="muted">Zufriedenheit</span>
              <strong>{(summary.satisfaction * 100).toFixed(0)}%</strong>
            </div>
          </div>
          <p className="muted">{summary.note}</p>

          <form className="panel row" onSubmit={onIncome}>
            <input value={amount} onChange={(e) => setAmount(e.target.value)} type="number" step="0.01" />
            <input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Beschreibung"
              style={{ flex: 1 }}
            />
            <button className="btn btn-accent" type="submit" disabled={!summary.enabled}>
              Einnahme buchen
            </button>
            <button
              className="btn"
              type="button"
              disabled={!summary.enabled}
              onClick={() => api.economy.paySalaries().then(load)}
            >
              Gehälter zahlen
            </button>
          </form>

          <div className="panel stack">
            <h2 style={{ margin: 0 }}>Ledger</h2>
            {ledger.map((row) => (
              <div key={row.id} className="row" style={{ justifyContent: 'space-between' }}>
                <span>
                  <span className="badge">{row.entry_type}</span> {row.description}
                </span>
                <strong>{row.amount.toFixed(2)}</strong>
              </div>
            ))}
            {ledger.length === 0 && <p className="muted">Keine Buchungen.</p>}
          </div>
        </>
      )}
    </div>
  )
}
