import { useEffect, useState, type FormEvent } from 'react'
import { api, formatApiError } from '../api/client'

type ProjectListItem = {
  id: number
  name: string
  description: string
  status: string
  progress_percent: number
  deadline?: string | null
}

type ProjectDetail = ProjectListItem & {
  tasks: {
    id: number
    title: string
    status: string
    parent_task_id?: number | null
    deadline?: string | null
    progress_percent: number
  }[]
  milestones: { id: number; title: string; is_done: boolean; due_at?: string | null }[]
  dependencies_blocking: { task_id: number; blocked_by: number; blocker_title: string }[]
  changes: { id: number; change_type: string; summary: string; created_at?: string }[]
  issues: { id: number; title: string; severity: string; status: string }[]
  files: { path: string; size: number }[]
}

export function ProjectsPage({ refreshKey }: { refreshKey: number }) {
  const [projects, setProjects] = useState<ProjectListItem[]>([])
  const [selected, setSelected] = useState<ProjectDetail | null>(null)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [milestone, setMilestone] = useState('')
  const [issueTitle, setIssueTitle] = useState('')
  const [depTask, setDepTask] = useState('')
  const [depOn, setDepOn] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [report, setReport] = useState<string | null>(null)

  const load = async () => {
    const list = await api.projects.list()
    setProjects(list)
    if (selected) {
      const detail = await api.projects.get(selected.id)
      setSelected(detail)
    }
  }

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  const onCreate = async (event: FormEvent) => {
    event.preventDefault()
    try {
      await api.projects.create({ name, description })
      setName('')
      setDescription('')
      await load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  const open = async (id: number) => {
    try {
      setSelected(await api.projects.get(id))
      setReport(null)
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Projekte</h1>
          <p className="muted">Meilensteine, Abhängigkeiten, Dateien, Verlauf und Statusberichte</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}
      {report && <div className="alert">{report}</div>}

      <form className="panel stack" onSubmit={onCreate}>
        <h2 style={{ margin: 0 }}>Neues Projekt</h2>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Name" required />
        <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={2} />
        <button className="btn btn-accent" type="submit">
          Anlegen
        </button>
      </form>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Übersicht</h2>
        {projects.map((p) => (
          <button key={p.id} className="btn" type="button" onClick={() => open(p.id)}>
            #{p.id} {p.name} · {p.progress_percent}% · {p.status}
          </button>
        ))}
        {projects.length === 0 && <p className="muted">Noch keine Projekte.</p>}
      </div>

      {selected && (
        <div className="panel stack">
          <h2 style={{ margin: 0 }}>
            {selected.name} ({selected.progress_percent}%)
          </h2>
          <p className="muted">{selected.description}</p>
          <div className="row">
            <button
              className="btn btn-accent"
              type="button"
              onClick={() =>
                api.projects.statusReport(selected.id).then((r) => {
                  setReport(r.summary)
                  return open(selected.id)
                })
              }
            >
              Statusbericht
            </button>
          </div>

          <h3>Meilensteine</h3>
          {selected.milestones.map((m) => (
            <div key={m.id}>
              {m.is_done ? '✓' : '○'} {m.title}
            </div>
          ))}
          <div className="row">
            <input value={milestone} onChange={(e) => setMilestone(e.target.value)} placeholder="Neuer Meilenstein" />
            <button
              className="btn"
              type="button"
              onClick={() =>
                api.projects.addMilestone(selected.id, { title: milestone }).then(() => {
                  setMilestone('')
                  return open(selected.id)
                })
              }
            >
              Hinzufügen
            </button>
          </div>

          <h3>Aufgaben / Unteraufgaben</h3>
          {selected.tasks.map((t) => (
            <div key={t.id}>
              #{t.id} {t.title} · {t.status}
              {t.parent_task_id ? ` (Unteraufgabe von #${t.parent_task_id})` : ''}
              {t.deadline ? ` · Deadline ${t.deadline}` : ''} · {t.progress_percent}%
            </div>
          ))}

          <h3>Abhängigkeiten (Blocker)</h3>
          {selected.dependencies_blocking.map((d, i) => (
            <div key={i} className="muted">
              Aufgabe #{d.task_id} wartet auf #{d.blocked_by} ({d.blocker_title})
            </div>
          ))}
          <div className="row">
            <input value={depTask} onChange={(e) => setDepTask(e.target.value)} placeholder="Task-ID" />
            <input value={depOn} onChange={(e) => setDepOn(e.target.value)} placeholder="hängt ab von ID" />
            <button
              className="btn"
              type="button"
              onClick={() =>
                api.projects
                  .addDependency({ task_id: Number(depTask), depends_on_task_id: Number(depOn) })
                  .then(() => open(selected.id))
              }
            >
              Abhängigkeit setzen
            </button>
          </div>

          <h3>Fehlerberichte</h3>
          {selected.issues.map((i) => (
            <div key={i.id}>
              [{i.severity}] {i.title} · {i.status}
            </div>
          ))}
          <div className="row">
            <input value={issueTitle} onChange={(e) => setIssueTitle(e.target.value)} placeholder="Fehlerbericht" />
            <button
              className="btn"
              type="button"
              onClick={() =>
                api.projects.addIssue(selected.id, { title: issueTitle }).then(() => {
                  setIssueTitle('')
                  return open(selected.id)
                })
              }
            >
              Melden
            </button>
          </div>

          <h3>Projektdateien</h3>
          {selected.files.map((f) => (
            <div key={f.path} className="muted">
              {f.path} ({f.size} B)
            </div>
          ))}
          {selected.files.length === 0 && <p className="muted">Keine Dateien im Projektordner.</p>}

          <h3>Änderungsverlauf</h3>
          {selected.changes.map((c) => (
            <div key={c.id} className="muted">
              [{c.change_type}] {c.summary}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
