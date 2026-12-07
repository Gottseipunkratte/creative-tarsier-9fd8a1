import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { api, formatApiError } from '../api/client'
import type { Employee, StatusOption, Task, TaskStatus } from '../types'

const BOARD_COLUMNS: TaskStatus[] = [
  'offen',
  'zugewiesen',
  'in_bearbeitung',
  'qualitaetskontrolle',
  'wartet_auf_freigabe',
  'ueberarbeitung',
  'wartet_auf_rueckmeldung',
  'geplant',
  'abgeschlossen',
  'fehlgeschlagen',
]

export function TasksPage({ refreshKey }: { refreshKey: number }) {
  const [tasks, setTasks] = useState<Task[]>([])
  const [employees, setEmployees] = useState<Employee[]>([])
  const [statuses, setStatuses] = useState<StatusOption[]>([])
  const [error, setError] = useState<string | null>(null)
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [assigneeId, setAssigneeId] = useState('')
  const [priority, setPriority] = useState('mittel')

  const labelFor = useMemo(() => {
    const map = new Map(statuses.map((s) => [s.value, s.label]))
    return (value: string) => map.get(value as TaskStatus) || value
  }, [statuses])

  const load = async () => {
    const [taskList, statusList, emps] = await Promise.all([
      api.tasks.list(),
      api.tasks.statuses(),
      api.employees.list(),
    ])
    setTasks(taskList)
    setStatuses(statusList)
    setEmployees(emps)
  }

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [refreshKey])

  const onCreate = async (event: FormEvent) => {
    event.preventDefault()
    setError(null)
    try {
      await api.tasks.create({
        title,
        description,
        priority,
        assignee_id: assigneeId ? Number(assigneeId) : null,
      })
      setTitle('')
      setDescription('')
      await load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  const startWork = async (task: Task) => {
    setError(null)
    try {
      await api.tasks.start(task.id)
      await load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  const move = async (task: Task, status: TaskStatus) => {
    setError(null)
    try {
      await api.tasks.update(task.id, { status })
      await load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  const grouped = BOARD_COLUMNS.map((status) => ({
    status,
    items: tasks.filter((task) => task.status === status),
  }))

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Aufgaben</h1>
          <p className="muted">Kanban mit allen 10 Status – echte Bearbeitung nur mit Provider</p>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}

      <form className="panel stack" onSubmit={onCreate}>
        <div className="form-grid">
          <label>
            Titel
            <input required value={title} onChange={(e) => setTitle(e.target.value)} />
          </label>
          <label>
            Priorität
            <select value={priority} onChange={(e) => setPriority(e.target.value)}>
              <option value="niedrig">niedrig</option>
              <option value="mittel">mittel</option>
              <option value="hoch">hoch</option>
              <option value="dringend">dringend</option>
            </select>
          </label>
          <label>
            Beschreibung
            <input value={description} onChange={(e) => setDescription(e.target.value)} />
          </label>
          <label>
            Zuweisen an
            <select value={assigneeId} onChange={(e) => setAssigneeId(e.target.value)}>
              <option value="">—</option>
              {employees.map((employee) => (
                <option key={employee.id} value={employee.id}>
                  {employee.first_name} {employee.last_name}
                </option>
              ))}
            </select>
          </label>
        </div>
        <button className="btn btn-primary" type="submit">
          Aufgabe anlegen
        </button>
      </form>

      <div className="kanban">
        {grouped.map((column) => (
          <div className="kanban-col" key={column.status}>
            <h3>
              {labelFor(column.status)} ({column.items.length})
            </h3>
            {column.items.map((task) => (
              <div className="task-card" key={task.id}>
                <h4>{task.title}</h4>
                <p className="muted" style={{ margin: '0 0 0.5rem', fontSize: '0.85rem' }}>
                  {task.description || 'Keine Beschreibung'}
                </p>
                <div className="row">
                  <span className="badge">{task.priority}</span>
                  {task.assignee_id ? (
                    <span className="badge">#{task.assignee_id}</span>
                  ) : (
                    <span className="badge warn">ohne Zuweisung</span>
                  )}
                </div>
                {task.result_summary && (
                  <p style={{ fontSize: '0.85rem', marginTop: '0.5rem' }}>
                    Ergebnis: {task.result_summary.slice(0, 160)}
                  </p>
                )}
                <div className="row" style={{ marginTop: '0.55rem' }}>
                  <button className="btn btn-primary" type="button" onClick={() => startWork(task)}>
                    Arbeit starten
                  </button>
                  <select
                    value={task.status}
                    onChange={(e) => move(task, e.target.value as TaskStatus)}
                  >
                    {statuses.map((status) => (
                      <option key={status.value} value={status.value}>
                        {status.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  )
}