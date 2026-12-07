import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, formatApiError } from '../api/client'
import type { Employee } from '../types'

export function MessengerPage({ refreshKey }: { refreshKey: number }) {
  const [channels, setChannels] = useState<{ id: number; name: string; channel_type: string }[]>([])
  const [employees, setEmployees] = useState<Employee[]>([])
  const [activeId, setActiveId] = useState<number | null>(null)
  const [messages, setMessages] = useState<
    {
      id: number
      sender_key: string
      body: string
      created_at?: string | null
      attachments: { id: number; filename: string; size_bytes: number }[]
    }[]
  >([])
  const [body, setBody] = useState('')
  const [channelName, setChannelName] = useState('')
  const [search, setSearch] = useState('')
  const [searchHits, setSearchHits] = useState<
    { id: number; channel_id: number; body: string; sender_key: string }[]
  >([])
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    const [chs, emps] = await Promise.all([api.messenger.channels(), api.employees.list()])
    setChannels(chs)
    setEmployees(emps)
    if (activeId) {
      setMessages(await api.messenger.history(activeId))
    }
  }

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [refreshKey, activeId])

  const send = async (event: FormEvent) => {
    event.preventDefault()
    if (!activeId || !body.trim()) return
    await api.messenger.post(activeId, body.trim())
    setBody('')
    setMessages(await api.messenger.history(activeId))
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Messenger</h1>
          <p className="muted">Direktnachrichten, Kanäle, Verlauf, Suche und Anhänge</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}

      <div className="panel row" style={{ alignItems: 'flex-end' }}>
        <label style={{ flex: 1 }}>
          Neuer Kanal
          <input value={channelName} onChange={(e) => setChannelName(e.target.value)} />
        </label>
        <button
          className="btn btn-primary"
          type="button"
          onClick={async () => {
            if (!channelName.trim()) return
            const ch = await api.messenger.createChannel({
              name: channelName.trim(),
              channel_type: 'group',
              member_keys: ['ceo'],
            })
            setChannelName('')
            setActiveId(ch.id)
            await load()
          }}
        >
          Kanal anlegen
        </button>
        <label>
          DM mit Mitarbeiter
          <select
            defaultValue=""
            onChange={async (e) => {
              if (!e.target.value) return
              const ch = await api.messenger.dm(`employee:${e.target.value}`)
              setActiveId(ch.id)
              await load()
            }}
          >
            <option value="">—</option>
            {employees.map((employee) => (
              <option key={employee.id} value={employee.id}>
                {employee.first_name} {employee.last_name}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="panel row">
        <input
          style={{ flex: 1 }}
          placeholder="Nachrichten durchsuchen…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button
          className="btn"
          type="button"
          onClick={async () => setSearchHits(await api.messenger.search(search))}
        >
          Suchen
        </button>
      </div>
      {searchHits.length > 0 && (
        <div className="panel">
          {searchHits.map((hit) => (
            <div key={hit.id} className="muted" style={{ marginBottom: '0.4rem' }}>
              #{hit.channel_id} · {hit.sender_key}: {hit.body}
            </div>
          ))}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '240px 1fr', gap: '0.9rem' }}>
        <div className="panel stack">
          <strong>Kanäle</strong>
          {channels.map((channel) => (
            <button
              key={channel.id}
              type="button"
              className={`btn ${activeId === channel.id ? 'btn-primary' : ''}`}
              onClick={() => setActiveId(channel.id)}
            >
              {channel.name}
              <span className="muted"> ({channel.channel_type})</span>
            </button>
          ))}
        </div>
        <div className="panel stack">
          {!activeId && <p className="muted">Kanal wählen oder anlegen.</p>}
          {activeId && (
            <>
              <div className="stack" style={{ maxHeight: 420, overflow: 'auto' }}>
                {messages.map((message) => (
                  <div key={message.id}>
                    <strong>{message.sender_key}</strong>
                    <span className="muted"> · {message.created_at || ''}</span>
                    <div>{message.body}</div>
                    {message.attachments?.map((attachment) => (
                      <span key={attachment.id} className="badge">
                        Anhang: {attachment.filename} ({attachment.size_bytes} B)
                      </span>
                    ))}
                  </div>
                ))}
              </div>
              <form className="row" onSubmit={send}>
                <input
                  style={{ flex: 1 }}
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  placeholder="Nachricht schreiben…"
                />
                <button className="btn btn-primary" type="submit">
                  Senden
                </button>
              </form>
            </>
          )}
        </div>
      </div>
    </div>
  )
}