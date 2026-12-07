import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, formatApiError } from '../api/client'
import type { Employee } from '../types'

type MeetingListItem = {
  id: number
  title: string
  topic: string
  room_id?: number | null
  status: string
}

type MeetingDetail = {
  id: number
  title: string
  topic: string
  status: string
  protocol: string
  decisions: string[]
  participants: { key: string; employee_id?: number | null }[]
  messages: { id: number; speaker_key: string; body: string }[]
  votes: {
    id: number
    question: string
    options: string[]
    ballots: Record<string, string>
    is_open: boolean
  }[]
}

export function MeetingsPage({ refreshKey }: { refreshKey: number }) {
  const [meetings, setMeetings] = useState<MeetingListItem[]>([])
  const [employees, setEmployees] = useState<Employee[]>([])
  const [active, setActive] = useState<MeetingDetail | null>(null)
  const [title, setTitle] = useState('')
  const [topic, setTopic] = useState('')
  const [selected, setSelected] = useState<number[]>([])
  const [userMsg, setUserMsg] = useState('')
  const [decision, setDecision] = useState('')
  const [voteQuestion] = useState('Sollen wir fortfahren?')
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<string | null>(null)

  const load = async () => {
    const [list, emps] = await Promise.all([api.meetings.list(), api.employees.list()])
    setMeetings(list)
    setEmployees(emps)
  }

  const openMeeting = async (id: number) => {
    setActive(await api.meetings.get(id))
  }

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  const create = async (event: FormEvent) => {
    event.preventDefault()
    try {
      const created = await api.meetings.create({
        title,
        topic,
        participant_keys: selected.map((id) => `employee:${id}`),
      })
      setTitle('')
      setTopic('')
      await load()
      await openMeeting(created.id)
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Besprechungen</h1>
          <p className="muted">
            Teilnehmer, Diskussion, Abstimmung, Protokoll – sichtbar im Besprechungsraum
          </p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}
      {info && <div className="alert">{info}</div>}

      <form className="panel stack" onSubmit={create}>
        <div className="form-grid">
          <label>
            Titel
            <input required value={title} onChange={(e) => setTitle(e.target.value)} />
          </label>
          <label>
            Thema
            <input value={topic} onChange={(e) => setTopic(e.target.value)} />
          </label>
        </div>
        <div className="row">
          {employees.map((employee) => {
            const checked = selected.includes(employee.id)
            return (
              <button
                key={employee.id}
                type="button"
                className={`btn ${checked ? 'btn-primary' : ''}`}
                onClick={() =>
                  setSelected((prev) =>
                    checked ? prev.filter((id) => id !== employee.id) : [...prev, employee.id],
                  )
                }
              >
                {employee.first_name} {employee.last_name}
              </button>
            )
          })}
        </div>
        <button className="btn btn-primary" type="submit">
          Besprechung anlegen
        </button>
      </form>

      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>Titel</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {meetings.map((meeting) => (
              <tr key={meeting.id}>
                <td>{meeting.title}</td>
                <td>
                  <span className="badge">{meeting.status}</span>
                </td>
                <td>
                  <button className="btn" type="button" onClick={() => openMeeting(meeting.id)}>
                    Öffnen
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {active && (
        <div className="panel stack">
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <h2 style={{ margin: 0 }}>
              {active.title} · {active.status}
            </h2>
            <button className="btn" type="button" onClick={() => setActive(null)}>
              Schließen
            </button>
          </div>
          <p className="muted">{active.topic}</p>
          <div className="row">
            <button
              className="btn btn-primary"
              type="button"
              onClick={async () => {
                await api.meetings.start(active.id)
                await openMeeting(active.id)
              }}
            >
              Starten
            </button>
            <button
              className="btn"
              type="button"
              onClick={async () => {
                const result = await api.meetings.discuss(active.id)
                setInfo(`${result.messages.length} Beiträge erzeugt`)
                await openMeeting(active.id)
              }}
            >
              Diskussionsrunde (KI)
            </button>
            <button
              className="btn"
              type="button"
              onClick={async () => {
                await api.meetings.createVote(active.id, {
                  question: voteQuestion,
                  options: ['Ja', 'Nein', 'Enthaltung'],
                })
                await openMeeting(active.id)
              }}
            >
              Abstimmung öffnen
            </button>
            <button
              className="btn btn-accent"
              type="button"
              onClick={async () => {
                const result = await api.meetings.finish(active.id, true)
                setInfo(`Abgeschlossen, Aufgaben: ${(result.task_ids || []).join(', ') || '—'}`)
                await load()
                await openMeeting(active.id)
              }}
            >
              Beenden + Aufgaben
            </button>
          </div>

          <form
            className="row"
            onSubmit={async (event) => {
              event.preventDefault()
              if (!userMsg.trim()) return
              await api.meetings.postMessage(active.id, userMsg.trim())
              setUserMsg('')
              await openMeeting(active.id)
            }}
          >
            <input
              style={{ flex: 1 }}
              placeholder="Als Geschäftsführung mitreden…"
              value={userMsg}
              onChange={(e) => setUserMsg(e.target.value)}
            />
            <button className="btn btn-primary" type="submit">
              Senden
            </button>
          </form>

          <div>
            <strong>Verlauf</strong>
            {active.messages.map((message) => (
              <div key={message.id} style={{ marginTop: 6 }}>
                <strong>{message.speaker_key}</strong>: {message.body}
              </div>
            ))}
          </div>

          {active.votes.map((vote) => (
            <div key={vote.id} className="stack">
              <strong>
                Abstimmung: {vote.question} {vote.is_open ? '(offen)' : '(geschlossen)'}
              </strong>
              <div className="row">
                {vote.options.map((option) => (
                  <button
                    key={option}
                    className="btn"
                    type="button"
                    disabled={!vote.is_open}
                    onClick={async () => {
                      await api.meetings.ballot(vote.id, 'ceo', option)
                      await openMeeting(active.id)
                    }}
                  >
                    {option}
                  </button>
                ))}
              </div>
              <code style={{ fontSize: '0.8rem' }}>{JSON.stringify(vote.ballots)}</code>
            </div>
          ))}

          <div className="row">
            <input
              style={{ flex: 1 }}
              placeholder="Entscheidung hinzufügen"
              value={decision}
              onChange={(e) => setDecision(e.target.value)}
            />
            <button
              className="btn"
              type="button"
              onClick={async () => {
                if (!decision.trim()) return
                await api.meetings.decide(active.id, [...(active.decisions || []), decision.trim()])
                setDecision('')
                await openMeeting(active.id)
              }}
            >
              Beschluss speichern
            </button>
          </div>
          <div>
            <strong>Entscheidungen</strong>
            <ul>
              {(active.decisions || []).map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
          {active.protocol && (
            <div>
              <strong>Protokoll</strong>
              <pre style={{ whiteSpace: 'pre-wrap', fontSize: '0.85rem' }}>{active.protocol}</pre>
            </div>
          )}
        </div>
      )}
    </div>
  )
}