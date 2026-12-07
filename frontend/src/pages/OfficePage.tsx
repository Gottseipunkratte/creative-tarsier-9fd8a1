import { useEffect, useRef, useState } from 'react'
import Phaser from 'phaser'
import { api, formatApiError } from '../api/client'
import { useWebSocket } from '../hooks/useWebSocket'
import { OfficeScene, type OfficeEmployee, type OfficeLayout } from '../office/OfficeScene'
import type { Task } from '../types'

type ContextMenu = { x: number; y: number; employee: OfficeEmployee }

export function OfficePage() {
  const hostRef = useRef<HTMLDivElement | null>(null)
  const gameRef = useRef<Phaser.Game | null>(null)
  const sceneRef = useRef<OfficeScene | null>(null)
  const [layout, setLayout] = useState<OfficeLayout | null>(null)
  const [selected, setSelected] = useState<OfficeEmployee | null>(null)
  const [tasks, setTasks] = useState<Task[]>([])
  const [context, setContext] = useState<ContextMenu | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [roomName, setRoomName] = useState('')
  const [chatBody, setChatBody] = useState('')

  const load = async () => {
    const data = (await api.office.layout()) as OfficeLayout
    setLayout(data)
    sceneRef.current?.setLayout(data)
    return data
  }

  useEffect(() => {
    load().catch((err) => setError(formatApiError(err)))
  }, [])

  useEffect(() => {
    if (!hostRef.current || !layout || gameRef.current) return
    const callbacks = {
      onSelectEmployee: async (employee: OfficeEmployee) => {
        setContext(null)
        setSelected(employee)
        const all = await api.tasks.list()
        setTasks(all.filter((task) => task.assignee_id === employee.id))
      },
      onContextEmployee: (employee: OfficeEmployee, screen: { x: number; y: number }) => {
        setContext({ employee, x: screen.x, y: screen.y })
      },
      onEmptyClick: () => setContext(null),
    }
    const game = new Phaser.Game({
      type: Phaser.AUTO,
      parent: hostRef.current,
      width: hostRef.current.clientWidth || 960,
      height: 560,
      backgroundColor: '#0b1620',
      scene: [OfficeScene],
      scale: { mode: Phaser.Scale.RESIZE },
    })
    game.scene.start('OfficeScene', { layout, callbacks })
    gameRef.current = game
    sceneRef.current = game.scene.getScene('OfficeScene') as OfficeScene
    return () => {
      game.destroy(true)
      gameRef.current = null
      sceneRef.current = null
    }
  }, [layout])

  useWebSocket((event) => {
    if (event.type === 'office.presence' || event.type === 'employee.status') {
      const payload = event.payload as {
        employee_id?: number
        tile_x?: number
        tile_y?: number
        visual_activity?: string
        work_status?: string
      }
      if (payload.employee_id != null) {
        sceneRef.current?.updatePresence(payload.employee_id, payload)
      } else {
        load().catch(() => undefined)
      }
    }
    if (event.type === 'office.layout' || event.type === 'meeting.updated') {
      load().catch(() => undefined)
    }
  })

  return (
    <div className="stack">
      <div className="topbar">
        <div>
          <h1>Virtuelles Büro</h1>
          <p className="muted">
            Phaser-3-Pixel-Büro · Status live per WebSocket · Rechtsklick = Kontextmenü
          </p>
        </div>
        <div className="row">
          <input
            placeholder="Neuer Raumname"
            value={roomName}
            onChange={(e) => setRoomName(e.target.value)}
          />
          <button
            className="btn btn-primary"
            type="button"
            onClick={async () => {
              if (!roomName.trim()) return
              const key = `custom_${Date.now()}`
              await api.office.createRoom({
                key,
                name: roomName.trim(),
                room_type: 'work',
                x: 20,
                y: 26,
                width: 8,
                height: 5,
                with_furniture: true,
              })
              setRoomName('')
              await load()
            }}
          >
            Raum hinzufügen
          </button>
        </div>
      </div>
      {error && <div className="alert danger">{error}</div>}

      <div className="panel" style={{ padding: 0, overflow: 'hidden', position: 'relative' }}>
        <div ref={hostRef} style={{ width: '100%', height: 560 }} />
        {context && (
          <div
            className="panel"
            style={{
              position: 'absolute',
              left: context.x,
              top: context.y,
              zIndex: 20,
              minWidth: 180,
              padding: '0.6rem',
            }}
          >
            <strong>
              {context.employee.first_name} {context.employee.last_name}
            </strong>
            <div className="stack" style={{ marginTop: 8 }}>
              <button
                className="btn"
                type="button"
                onClick={() => {
                  setSelected(context.employee)
                  setContext(null)
                }}
              >
                Profil öffnen
              </button>
              <button
                className="btn"
                type="button"
                onClick={async () => {
                  await api.messenger.dm(`employee:${context.employee.id}`)
                  setContext(null)
                }}
              >
                Nachricht senden
              </button>
              <button className="btn" type="button" onClick={() => setContext(null)}>
                Schließen
              </button>
            </div>
          </div>
        )}
      </div>

      {selected && (
        <div className="panel stack">
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <h2 style={{ margin: 0 }}>
              {selected.first_name} {selected.last_name}
            </h2>
            <button className="btn" type="button" onClick={() => setSelected(null)}>
              Schließen
            </button>
          </div>
          <p className="muted">
            {selected.position || 'Ohne Position'} · Status {selected.work_status} · Aktivität{' '}
            {selected.presence.visual_activity}
          </p>
          <p>{selected.personality || 'Keine Persönlichkeit hinterlegt.'}</p>
          <div>
            <strong>Fähigkeiten</strong>
            <div className="row" style={{ marginTop: 6 }}>
              {(selected.skills || []).map((skill) => (
                <span className="badge" key={skill}>
                  {skill}
                </span>
              ))}
              {(selected.skills || []).length === 0 && <span className="muted">Keine</span>}
            </div>
          </div>
          <div>
            <strong>Erinnerungen</strong>
            <ul>
              {(selected.memory || []).slice(-5).map((item, index) => (
                <li key={index}>
                  <code style={{ fontSize: '0.8rem' }}>{JSON.stringify(item)}</code>
                </li>
              ))}
              {(selected.memory || []).length === 0 && <li className="muted">Noch keine</li>}
            </ul>
          </div>
          <div>
            <strong>Aufgaben</strong>
            <ul>
              {tasks.map((task) => (
                <li key={task.id}>
                  {task.title} · {task.status}
                </li>
              ))}
              {tasks.length === 0 && <li className="muted">Keine zugewiesenen Aufgaben</li>}
            </ul>
          </div>
          <form
            className="row"
            onSubmit={async (event) => {
              event.preventDefault()
              if (!chatBody.trim()) return
              const channel = await api.messenger.dm(`employee:${selected.id}`)
              await api.messenger.post(channel.id, chatBody.trim())
              setChatBody('')
            }}
          >
            <input
              style={{ flex: 1 }}
              placeholder="Direktnachricht…"
              value={chatBody}
              onChange={(e) => setChatBody(e.target.value)}
            />
            <button className="btn btn-primary" type="submit">
              Chat
            </button>
          </form>
        </div>
      )}
    </div>
  )
}