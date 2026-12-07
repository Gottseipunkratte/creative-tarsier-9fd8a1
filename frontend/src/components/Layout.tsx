import { NavLink, Outlet } from 'react-router-dom'
import { useTheme } from '../hooks/useTheme'

const links = [
  { to: '/', label: 'Dashboard' },
  { to: '/employees', label: 'Mitarbeiter' },
  { to: '/departments', label: 'Abteilungen' },
  { to: '/tasks', label: 'Aufgaben' },
  { to: '/projects', label: 'Projekte' },
  { to: '/tools', label: 'Werkzeuge' },
  { to: '/messenger', label: 'Messenger' },
  { to: '/meetings', label: 'Besprechungen' },
  { to: '/office', label: 'Büro' },
  { to: '/brain', label: 'Second Brain' },
  { to: '/automation', label: 'Zeitplaner' },
  { to: '/economy', label: 'Wirtschaft' },
  { to: '/voice', label: 'Sprache' },
  { to: '/presets', label: 'RTX-Presets' },
  { to: '/backup', label: 'Backup' },
  { to: '/mcp', label: 'MCP' },
  { to: '/providers', label: 'KI-Provider' },
  { to: '/logs', label: 'Aktionsprotokoll' },
]

export function Layout({
  connected,
  emergency,
  onToggleEmergency,
}: {
  connected: boolean
  emergency: boolean
  onToggleEmergency: () => void
}) {
  const { theme, toggle } = useTheme()

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          Virtuelle KI-Firma
          <span>AI Company Manager</span>
        </div>
        <nav className="nav">
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.to === '/'}>
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="stack" style={{ marginTop: 'auto' }}>
          <div className="row">
            <span className={`dot ${connected ? '' : 'off'}`} />
            <span style={{ fontSize: '0.85rem' }}>
              {connected ? 'Live verbunden' : 'WebSocket getrennt'}
            </span>
          </div>
          <button className="btn" onClick={toggle} type="button">
            {theme === 'light' ? 'Dunkler Modus' : 'Heller Modus'}
          </button>
          <button
            className={`btn ${emergency ? 'btn-accent' : 'btn-danger'}`}
            onClick={onToggleEmergency}
            type="button"
          >
            {emergency ? 'Not-Aus aufheben' : 'Not-Aus'}
          </button>
        </div>
      </aside>
      <main className="main">
        {emergency && (
          <div className="alert danger" style={{ marginBottom: '1rem' }}>
            Not-Aus aktiv: Neue KI-Jobs werden nicht gestartet. Wartende Jobs wurden gestoppt.
          </div>
        )}
        <Outlet />
      </main>
    </div>
  )
}