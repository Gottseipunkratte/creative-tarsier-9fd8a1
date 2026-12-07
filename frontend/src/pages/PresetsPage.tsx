import { useEffect, useState } from 'react'
import { api, formatApiError } from '../api/client'

export function PresetsPage({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<Record<string, unknown> | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.presets
      .rtx2080ti()
      .then(setData)
      .catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  if (error) return <div className="alert danger">{error}</div>
  if (!data) return <p className="muted">Lade Presets…</p>

  const ollama = data.ollama as {
    recommended_models: { name: string; approx_vram_gb: number; role: string }[]
    pull_commands: string[]
  }
  const lm = data.lm_studio as { recommended_gguf: string[]; server: Record<string, unknown> }
  const runtime = data.runtime_defaults as Record<string, unknown>

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>RTX 2080 Ti Presets</h1>
          <p className="muted">Ein geteiltes Modell, getrennte Systemprompts – 11 GB VRAM</p>
        </div>
      </div>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Ollama</h2>
        {ollama.recommended_models.map((m) => (
          <div key={m.name}>
            <strong>{m.name}</strong> · ~{m.approx_vram_gb} GB · {m.role}
          </div>
        ))}
        <pre style={{ whiteSpace: 'pre-wrap' }}>{ollama.pull_commands.join('\n')}</pre>
      </div>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>LM Studio</h2>
        <ul>
          {lm.recommended_gguf.map((name) => (
            <li key={name}>{name}</li>
          ))}
        </ul>
        <pre style={{ whiteSpace: 'pre-wrap' }}>{JSON.stringify(lm.server, null, 2)}</pre>
      </div>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Runtime</h2>
        <pre style={{ whiteSpace: 'pre-wrap' }}>{JSON.stringify(runtime, null, 2)}</pre>
      </div>
    </div>
  )
}