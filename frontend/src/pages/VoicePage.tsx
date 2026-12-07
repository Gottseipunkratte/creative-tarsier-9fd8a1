import { useEffect, useRef, useState } from 'react'
import { api, formatApiError } from '../api/client'

type VoiceStatus = {
  recording_supported: boolean
  transcription: { available: boolean; engine?: string | null; message?: string }
}

type VoiceMsg = {
  id: number
  sender_key: string
  duration_ms: number
  transcript?: string | null
  transcription_status: string
}

export function VoicePage({ refreshKey }: { refreshKey: number }) {
  const [status, setStatus] = useState<VoiceStatus | null>(null)
  const [messages, setMessages] = useState<VoiceMsg[]>([])
  const [recording, setRecording] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const mediaRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])

  const load = () => {
    Promise.all([api.voice.status(), api.voice.list()])
      .then(([s, list]) => {
        setStatus(s)
        setMessages(list)
      })
      .catch((err) => setError(formatApiError(err)))
  }

  useEffect(() => {
    load()
  }, [refreshKey])

  const start = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const recorder = new MediaRecorder(stream)
      chunksRef.current = []
      recorder.ondataavailable = (ev) => {
        if (ev.data.size) chunksRef.current.push(ev.data)
      }
      recorder.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' })
        try {
          await api.voice.upload(blob, 'ceo')
          load()
        } catch (err) {
          setError(formatApiError(err))
        }
        stream.getTracks().forEach((t) => t.stop())
      }
      mediaRef.current = recorder
      recorder.start()
      setRecording(true)
    } catch {
      setError('Mikrofonzugriff nicht möglich.')
    }
  }

  const stop = () => {
    mediaRef.current?.stop()
    setRecording(false)
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Sprachnachrichten</h1>
          <p className="muted">Optionale Erweiterung – Aufnahme im Browser</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}

      {status && (
        <div className={`alert ${status.transcription.available ? '' : 'danger'}`}>
          {status.transcription.available
            ? `Lokale Transkription verfügbar (${status.transcription.engine})`
            : status.transcription.message || 'Transkription deaktiviert'}
        </div>
      )}

      <div className="panel row">
        {!recording ? (
          <button className="btn btn-accent" type="button" onClick={start}>
            Aufnahme starten
          </button>
        ) : (
          <button className="btn btn-danger" type="button" onClick={stop}>
            Stoppen & hochladen
          </button>
        )}
      </div>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Nachrichten</h2>
        {messages.map((m) => (
          <div key={m.id}>
            <strong>#{m.id}</strong> {m.sender_key} · {m.duration_ms} ms ·{' '}
            <span className="badge">{m.transcription_status}</span>
            {m.transcript && <div className="muted">{m.transcript}</div>}
          </div>
        ))}
        {messages.length === 0 && <p className="muted">Noch keine Sprachnachrichten.</p>}
      </div>
    </div>
  )
}
