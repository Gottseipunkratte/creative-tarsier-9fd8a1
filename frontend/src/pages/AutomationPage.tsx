import { useEffect, useState, type FormEvent } from 'react'
import { api, formatApiError } from '../api/client'

type Job = {
  id: number
  name: string
  job_type: string
  cron_expr: string
  is_enabled: boolean
  is_paused: boolean
  run_count: number
  last_error?: string | null
  next_run_at?: string | null
}

type Report = { id: number; report_date: string; summary: string }

export function AutomationPage({ refreshKey }: { refreshKey: number }) {
  const [enabled, setEnabled] = useState(true)
  const [jobs, setJobs] = useState<Job[]>([])
  const [reports, setReports] = useState<Report[]>([])
  const [name, setName] = useState('')
  const [cron, setCron] = useState('every:60min')
  const [jobType, setJobType] = useState('status_report')
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    Promise.all([api.automation.enabled(), api.automation.jobs(), api.automation.reports()])
      .then(([en, jobList, reps]) => {
        setEnabled(en.enabled)
        setJobs(jobList)
        setReports(reps)
      })
      .catch((err) => setError(formatApiError(err)))
  }

  useEffect(() => {
    load()
  }, [refreshKey])

  const toggleGlobal = async () => {
    const result = await api.automation.setEnabled(!enabled)
    setEnabled(result.enabled)
  }

  const onCreate = async (event: FormEvent) => {
    event.preventDefault()
    try {
      await api.automation.createJob({ name, cron_expr: cron, job_type: jobType })
      setName('')
      load()
    } catch (err) {
      setError(formatApiError(err))
    }
  }

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Zeitplaner</h1>
          <p className="muted">Cron-artige Automatisierung mit globalem Schalter und Loop-Schutz</p>
        </div>
        <button className={`btn ${enabled ? 'btn-danger' : 'btn-accent'}`} onClick={toggleGlobal} type="button">
          {enabled ? 'Automatisierung pausieren' : 'Automatisierung aktivieren'}
        </button>
      </div>
      {error && <div className="alert danger">{error}</div>}

      <form className="panel stack" onSubmit={onCreate}>
        <h2 style={{ margin: 0 }}>Neuen Job anlegen</h2>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Name" required />
        <select value={jobType} onChange={(e) => setJobType(e.target.value)}>
          <option value="status_report">Statusbericht</option>
          <option value="daily_report">Tagesbericht</option>
          <option value="task_check">Aufgabenprüfung</option>
        </select>
        <input value={cron} onChange={(e) => setCron(e.target.value)} placeholder="every:60min oder 0 18 * * *" />
        <button className="btn btn-accent" type="submit">
          Anlegen
        </button>
      </form>

      <div className="panel stack">
        <h2 style={{ margin: 0 }}>Jobs</h2>
        {jobs.map((job) => (
          <div key={job.id} className="row" style={{ justifyContent: 'space-between' }}>
            <div>
              <strong>{job.name}</strong>{' '}
              <span className="badge">{job.job_type}</span>{' '}
              <span className="muted">{job.cron_expr}</span>
              <div className="muted">
                Läufe: {job.run_count}
                {job.last_error ? ` · Fehler: ${job.last_error}` : ''}
              </div>
            </div>
            <div className="row">
              {job.is_paused ? (
                <button className="btn" type="button" onClick={() => api.automation.resume(job.id).then(load)}>
                  Fortsetzen
                </button>
              ) : (
                <button className="btn" type="button" onClick={() => api.automation.pause(job.id).then(load)}>
                  Pausieren
                </button>
              )}
              <button className="btn btn-danger" type="button" onClick={() => api.automation.disable(job.id).then(load)}>
                Deaktivieren
              </button>
            </div>
          </div>
        ))}
      </div>

      <div className="panel stack">
        <div className="row" style={{ justifyContent: 'space-between' }}>
          <h2 style={{ margin: 0 }}>Tagesberichte</h2>
          <button className="btn" type="button" onClick={() => api.automation.runDaily().then(load)}>
            Jetzt erzeugen
          </button>
        </div>
        {reports.map((r) => (
          <div key={r.id}>
            <strong>{r.report_date}</strong>
            <div className="muted">{r.summary}</div>
          </div>
        ))}
        {reports.length === 0 && <p className="muted">Noch keine Berichte.</p>}
      </div>
    </div>
  )
}
